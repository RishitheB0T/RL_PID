/* hw_app.c : the multi-agent program, independent of the hardware - see hw_app.h */
#include "hw_app.h"
#include <math.h>
#include <string.h>

#define BARRIER() __sync_synchronize()        /* "dmb" on the Cortex-M4: writes land in this order */
#define MAX_STEPS_PER_POLL 200                /* catch-up limit after a pause */
#define STATUS_EVERY_MS 20

__attribute__((used)) hw_shared_t hw_shared;
hw_sim_t hw_sims[HW_MAX_PROCS];

static uint32_t (*g_cycles)(void);
static uint32_t g_last_ms, g_status_ms, g_window_ms, g_busy;
static int g_started;
static int g_n;

static uint32_t now_cycles(void) { return g_cycles ? g_cycles() : 0u; }

/* ===== board -> PC ===== */
static void metrics_out(hw_metrics_f_t *o, const hw_metrics_t *m, double dt)
{
    hw_snapshot_t s;
    hw_metrics_snapshot(m, dt, &s);
    o->kind = (float)s.kind;
    o->start = (float)s.start;
    o->elapsed = (float)s.elapsed;
    o->step = (float)s.step;
    o->overshoot = (float)s.overshoot;
    o->peak_deviation = (float)s.peak_deviation;
    o->rise_time = (float)s.rise_time;
    o->settling = (float)s.settling;
    o->settled = (float)s.settled;
    o->iae = (float)s.iae;
    o->ise = (float)s.ise;
    o->total_iae = (float)s.tot_iae;
    o->total_ise = (float)s.tot_ise;
    o->effort = (float)s.effort;
}

static void status_out(int i)
{
    const hw_sim_t *s = &hw_sims[i];
    hw_status_t *o = &hw_shared.status[i];
    int j;
    o->k = s->k;
    o->flags = (s->ran_away ? HW_ST_RAN_AWAY : 0u) | (s->has_twin ? HW_ST_COMPARE : 0u)
             | (s->main.ctrl == HW_CTRL_FIXED ? HW_ST_FIXED : 0u)
             | (s->has_twin && s->twin.ran_away ? HW_ST_TWIN_RAN_AWAY : 0u);
    o->t = (float)(s->k * s->info->dt);
    o->setpoint = (float)(s->has_pending ? s->pending : s->setpoint);   /* the setpoint asked for */
    o->noise = (float)s->noise;
    o->load = (float)s->load;
    for (j = 0; j < HW_MAX_PARAMS; j++) o->params[j] = j < s->info->n_params ? (float)s->params[j] : 0.0f;
    for (j = 0; j < 4; j++) o->fixed[j] = (float)s->fixed[j];
    o->last_y = (float)s->main.last_y;
    o->last_u = (float)s->main.last_u;
    metrics_out(&o->main, &s->main.metrics, s->info->dt);
    if (s->has_twin) metrics_out(&o->twin, &s->twin.metrics, s->info->dt);
    else memset(&o->twin, 0, sizeof o->twin);
}

static void publish_status(void)              /* all processes, under the sequence lock */
{
    int i;
    hw_shared.status_seq++;                   /* odd: being written */
    BARRIER();
    for (i = 0; i < g_n; i++) status_out(i);
    BARRIER();
    hw_shared.status_seq++;                   /* even: consistent */
}

static void push_record(int proc, const hw_sample_t *s)
{
    uint32_t n = hw_shared.write_count;
    hw_record_t *r = &hw_shared.ring[n % HW_RING_LEN];
    r->seq = 0xFFFFFFFFu;                     /* being written */
    BARRIER();
    r->k = s->k;
    r->proc = (uint16_t)proc;
    r->flags = (uint16_t)((s->decided ? HW_REC_DECIDED : 0u) | (s->ran_away ? HW_REC_RAN_AWAY : 0u)
             | (s->has_twin ? HW_REC_TWIN : 0u) | (s->has_twin && s->twin_ran_away ? HW_REC_TWIN_RAN_AWAY : 0u)
             | (s->ctrl == HW_CTRL_FIXED ? HW_REC_FIXED : 0u));
    r->t = (float)s->t;
    r->r = (float)s->r;
    r->y = (float)s->y;
    r->y_seen = (float)s->y_seen;
    r->u = (float)s->u;
    r->load = (float)s->load;
    r->Kp = (float)s->Kp;
    r->tau_i = (float)s->tau_i;
    r->tau_d = (float)s->tau_d;
    r->b = (float)s->b;
    r->x = (float)s->state[0];
    r->theta = (float)s->state[2];
    if (s->has_twin) {
        r->twin_y = (float)s->twin_y;
        r->twin_u = (float)s->twin_u;
        r->twin_Kp = (float)s->twin_Kp;
        r->twin_tau_i = (float)s->twin_tau_i;
        r->twin_tau_d = (float)s->twin_tau_d;
        r->twin_b = (float)s->twin_b;
        r->twin_x = (float)s->twin_state[0];
        r->twin_theta = (float)s->twin_state[2];
    } else {
        r->twin_y = r->twin_u = r->twin_Kp = r->twin_tau_i = r->twin_tau_d = r->twin_b = NAN;
        r->twin_x = r->twin_theta = NAN;
    }
    BARRIER();
    r->seq = n;
    BARRIER();
    hw_shared.write_count = n + 1;
}

/* ===== PC -> board ===== */
static int32_t run_command(uint32_t cmd, int32_t proc, int32_t ci, const float *f, uint32_t *k_out)
{
    hw_sim_t *s;
    if (proc < 0) proc = (int32_t)hw_shared.active;
    if (proc >= g_n) return HW_ERR_PROC;
    s = &hw_sims[proc];
    *k_out = s->k;
    switch (cmd) {
    case HW_CMD_PING: return HW_OK;
    case HW_CMD_SWITCH:
        if (ci < 0 || ci >= g_n) return HW_ERR_PROC;
        hw_shared.active = (uint32_t)ci;
        *k_out = hw_sims[ci].k;
        return HW_OK;
    case HW_CMD_SETPOINT: if (!isfinite(f[0])) return HW_ERR_ARG; hw_sim_set_setpoint(s, f[0]); return HW_OK;
    case HW_CMD_KICK: if (!isfinite(f[0])) return HW_ERR_ARG; hw_sim_kick(s, f[0]); return HW_OK;
    case HW_CMD_TAP: return (isfinite(f[0]) && hw_sim_tap(s, f[0])) ? HW_OK : HW_ERR_ARG;
    case HW_CMD_IMPULSE:
        if (!isfinite(f[0])) return HW_ERR_ARG;
        hw_sim_impulse(s, f[0], isfinite(f[1]) ? f[1] : 0.0);
        return HW_OK;
    case HW_CMD_LOAD: if (!isfinite(f[0])) return HW_ERR_ARG; hw_sim_set_load(s, f[0]); return HW_OK;
    case HW_CMD_NOISE: hw_sim_set_noise(s, f[0]); return HW_OK;
    case HW_CMD_PARAM: return hw_sim_set_param(s, ci, f[0]) ? HW_OK : HW_ERR_ARG;
    case HW_CMD_RESET_PARAMS: hw_sim_reset_params(s); return HW_OK;
    case HW_CMD_CONTROLLER:
        if (ci != HW_CTRL_RL && ci != HW_CTRL_FIXED) return HW_ERR_ARG;
        hw_sim_set_controller(s, ci);
        return HW_OK;
    case HW_CMD_FIXED_GAINS:
        if (!isfinite(f[0]) || !(f[1] >= 0) || !(f[2] >= 0)) return HW_ERR_ARG;
        hw_sim_set_fixed_gains(s, f[0], f[1], f[2]);
        return HW_OK;
    case HW_CMD_COMPARE: hw_sim_set_compare(s, ci != 0); return HW_OK;
    case HW_CMD_RESET:
        hw_sim_reset(s, ci != 0, isfinite(f[0]) ? f[0] : 0.0);
        *k_out = 0;
        return HW_OK;
    case HW_CMD_SPEED:
        if (!(f[0] > 0.0f && f[0] <= 100.0f)) return HW_ERR_ARG;
        hw_shared.speed = f[0];
        return HW_OK;
    case HW_CMD_PAUSE: hw_shared.paused = ci != 0; return HW_OK;
    case HW_CMD_RUN_ALL: hw_shared.run_all = ci != 0; return HW_OK;
    default: return HW_ERR_UNKNOWN;
    }
}

static int poll_mailbox(void)
{
    volatile hw_shared_t *sh = &hw_shared;
    uint32_t seq = sh->cmd_seq, k = 0;
    float f[3];
    int32_t res;
    if (seq == sh->ack_seq) return 0;
    BARRIER();                                /* the arguments were written before cmd_seq */
    f[0] = sh->cmd_f[0];
    f[1] = sh->cmd_f[1];
    f[2] = sh->cmd_f[2];
    res = run_command(sh->cmd, sh->cmd_proc, sh->cmd_i, f, &k);
    sh->ack_result = res;
    sh->ack_k = k;
    BARRIER();
    sh->ack_seq = seq;
    return 1;
}

/* ===== start-up ===== */
static void copy_str(char *dst, const char *src, size_t size)
{
    size_t i;
    for (i = 0; i + 1 < size && src && src[i]; i++) dst[i] = src[i];
    for (; i < size; i++) dst[i] = '\0';
}

void hw_app_init(uint32_t sysclk_hz, uint32_t (*cycles)(void))
{
    int i;
    memset(&hw_shared, 0, sizeof hw_shared);
    g_cycles = cycles;
    g_n = HW_N_PROCS < HW_MAX_PROCS ? HW_N_PROCS : HW_MAX_PROCS;
    hw_shared.layout = HW_LAYOUT;
    hw_shared.size = sizeof(hw_shared_t);
    hw_shared.record_size = sizeof(hw_record_t);
    hw_shared.ring_len = HW_RING_LEN;
    hw_shared.n_procs = (uint32_t)g_n;
    hw_shared.sysclk_hz = sysclk_hz;
    hw_shared.info_size = sizeof(hw_info_t);
    hw_shared.status_size = sizeof(hw_status_t);
    hw_shared.speed = 1.0f;
    BARRIER();
    hw_shared.magic = HW_MAGIC;               /* the bridge can find the block from now on */

    for (i = 0; i < g_n; i++) {
        const hw_proc_t *p = &HW_PROCS[i];
        hw_info_t *in = &hw_shared.info[i];
        hw_step_result_t r;
        copy_str(in->id, p->id, sizeof in->id);
        copy_str(in->agent, p->agent ? p->agent->name : "", sizeof in->agent);
        in->dt = (float)p->dt;
        in->default_speed = (float)p->default_speed;
        in->n_params = (uint32_t)p->n_params;
        /* the step test on the chip, RL agent and fixed PID (the engine's runStepTest) */
        r = hw_step_test(p, HW_CTRL_RL, 200, NULL);
        in->step_rl[0] = (float)r.overshoot; in->step_rl[1] = (float)r.settling;
        in->step_rl[2] = (float)r.ise;       in->step_rl[3] = (float)r.iae;
        in->step_rl_completed = !r.ran_away;
        r = hw_step_test(p, HW_CTRL_FIXED, 200, NULL);
        in->step_fixed[0] = (float)r.overshoot; in->step_fixed[1] = (float)r.settling;
        in->step_fixed[2] = (float)r.ise;       in->step_fixed[3] = (float)r.iae;
        in->step_fixed_completed = !r.ran_away;
        if (p->has_expected) {
            int j;
            for (j = 0; j < 4; j++) in->expected[j] = (float)p->expected[j];
        } else {
            in->expected[0] = in->expected[1] = in->expected[2] = in->expected[3] = NAN;
        }
        if (p->agent) {                       /* time of one network decision */
            double obs[3] = {p->test_step, 0.0, 0.0}, act[4];
            uint32_t t0 = now_cycles();
            hw_policy(p->agent, obs, act);
            in->policy_cycles = now_cycles() - t0;
        }
        /* the live sim: RL agent, twin (fixed PID) on, starting with the step test's setpoint */
        hw_sim_init(&hw_sims[i], p, HW_CTRL_RL, 1, 1);
        hw_sim_reset(&hw_sims[i], 1, p->test_step);
    }
    publish_status();
    BARRIER();
    hw_shared.boot_done = 1;
}

/* ===== real time ===== */
void hw_app_poll(uint32_t now_ms)
{
    uint32_t elapsed, c0 = now_cycles();
    int i, stepped = 0, command;
    if (!g_started) { g_started = 1; g_last_ms = g_status_ms = g_window_ms = now_ms; }
    hw_shared.loops++;
    hw_shared.uptime_ms = now_ms;

    command = poll_mailbox();

    elapsed = now_ms - g_last_ms;
    if (elapsed > 0) {
        g_last_ms = now_ms;
        if (elapsed > 250) elapsed = 250;     /* e.g. after the debugger halted the chip */
        if (!hw_shared.paused) {
            for (i = 0; i < g_n; i++) {
                hw_sim_t *s = &hw_sims[i];
                int n;
                if (!hw_shared.run_all && (uint32_t)i != hw_shared.active) continue;
                s->acc += (double)elapsed / 1000.0 * hw_shared.speed * s->info->default_speed / s->info->dt;
                n = (int)floor(s->acc);
                s->acc -= n;
                if (n > MAX_STEPS_PER_POLL) n = MAX_STEPS_PER_POLL;
                while (n-- > 0) {
                    hw_sample_t smp;
                    uint32_t t0 = now_cycles(), dc;
                    if (!hw_sim_step(s, &smp)) { s->acc = 0.0; break; }
                    dc = now_cycles() - t0;
                    if (dc > hw_shared.step_cycles_max) hw_shared.step_cycles_max = dc;
                    push_record(i, &smp);
                    stepped = 1;
                }
            }
        }
    }
    if (command || (stepped && now_ms - g_status_ms >= STATUS_EVERY_MS)) {   /* a command: at once */
        publish_status();
        g_status_ms = now_ms;
    }

    g_busy += now_cycles() - c0;              /* load over the last second */
    if (now_ms - g_window_ms >= 1000) {
        double total = (double)hw_shared.sysclk_hz / 1000.0 * (now_ms - g_window_ms);
        hw_shared.cpu_load_permille = total > 0 ? (uint32_t)(1000.0 * g_busy / total) : 0u;
        g_busy = 0;
        g_window_ms = now_ms;
    }
}

void hw_app_next_process(void)
{
    hw_shared.active = (hw_shared.active + 1u) % (uint32_t)g_n;
}

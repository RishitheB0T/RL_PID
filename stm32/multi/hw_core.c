/* hw_core.c : the browser engine's simulation in plain C - see hw_core.h
 * -----------------------------------------------------------------------------
 *   hw_policy, hw_action_to_gains   showcase/engine/agent.js   (core/versions.py to_gains)
 *   pid_control                     showcase/engine/pid.js     (core/pid.py)
 *   plant_*                         showcase/engine/plants.js, pendulum.js (cases/cs1-4.py)
 *   metrics_*                       showcase/engine/metrics.js (core/tools.py score)
 *   lane_sample, hw_sim_*           showcase/engine/sim.js     Lane, Sim
 * -----------------------------------------------------------------------------
 */
#include "hw_core.h"
#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif
#define DEG (180.0 / M_PI)
#define GRAVITY 9.8

static double clip(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }

/* ===== the network (agent.js) ===== */
void hw_policy(const hw_agent_t *a, const double obs[3], double action[4])
{
    float x[HW_MAX_WIDTH], h[HW_MAX_WIDTH];
    int i, j, l, width = 3;
    for (i = 0; i < 3; i++) {                     /* VecNormalize, in double, then float */
        double z = ((double)(float)obs[i] - a->obs_mean[i]) / sqrt(a->obs_var[i] + a->obs_eps);
        x[i] = (float)clip(z, -a->obs_clip, a->obs_clip);
    }
    for (l = 0; l < a->n_layers; l++) {           /* out = act(W x + b), float like PyTorch */
        const hw_layer_t *L = &a->layers[l];
        for (j = 0; j < L->n_out; j++) {
            const float *row = L->W + (size_t)j * L->n_in;
            float s = L->b[j];
            for (i = 0; i < L->n_in; i++) s += row[i] * x[i];
            h[j] = L->tanh_act ? tanhf(s) : s;
        }
        width = L->n_out;
        memcpy(x, h, sizeof(float) * (size_t)width);
    }
    for (i = 0; i < 4; i++)
        action[i] = i < width ? clip((double)x[i], a->action_lo, a->action_hi) : 0.0;
}

hw_gains_t hw_action_to_gains(const hw_agent_t *a, const double act[4])
{
    hw_gains_t g;
    if (a->gain_anchor) {
        g.Kp = a->anchor[0] * pow(a->kp_factor, act[0]);
        g.tau_i = a->anchor[1] * pow(a->ti_factor, act[1]);
        g.tau_d = a->anchor[2] + act[2] * a->td_span;
        if (g.tau_d < 0.0) g.tau_d = 0.0;
        g.b = a->layers[a->n_layers - 1].n_out > 3 ? a->b_low + (act[3] + 1.0) / 2.0 * (a->b_high - a->b_low) : 1.0;
    } else {
        g.Kp = a->low[0] + (act[0] + 1.0) / 2.0 * (a->high[0] - a->low[0]);
        g.tau_i = a->low[1] + (act[1] + 1.0) / 2.0 * (a->high[1] - a->low[1]);
        g.tau_d = a->low[2] + (act[2] + 1.0) / 2.0 * (a->high[2] - a->low[2]);
        g.b = a->layers[a->n_layers - 1].n_out > 3 ? (act[3] + 1.0) / 2.0 : 1.0;
    }
    return g;
}

/* ===== the PID (pid.js) ===== */
static void pid_reset(hw_pid_t *p) { p->integral = 0.0; p->y_prev = 0.0; p->has_prev = 0; }

static double pid_control(hw_pid_t *p, double dt, double limit, double r, double y, const hw_gains_t *g)
{
    double e = r - y;
    double dy = p->has_prev ? y - p->y_prev : 0.0;
    double u;
    p->integral = clip(p->integral + g->Ki * e * dt, -limit, limit);
    u = g->Kp * (g->b * r - y) + p->integral - (g->Kd * dy) / dt;
    p->y_prev = y;
    p->has_prev = 1;
    return clip(u, -limit, limit);
}

/* ===== the plants (plants.js, pendulum.js) ===== */
static double param(const hw_proc_t *info, const double *params, const char *key)
{
    int i;
    for (i = 0; i < info->n_params; i++)
        if (strcmp(info->params[i].key, key) == 0) return params[i];
    return 1.0;
}

static void discretise(double a, double K, double dt, double *A, double *B)
{
    double e = exp(a * dt);
    *A = e;
    *B = (K * (e - 1.0)) / a;
}

/* A, B, d (and the pendulum's numbers) from the parameters; the state is kept */
static void plant_coeffs(hw_plant_t *p, const hw_proc_t *info, const double *params, int *d)
{
    *d = 0;
    switch (info->plant) {
    case HW_PLANT_CS1:
        discretise(param(info, params, "a"), param(info, params, "K"), 0.1, &p->A, &p->B);
        break;
    case HW_PLANT_CS2:
        discretise(param(info, params, "a"), param(info, params, "K"), 0.1, &p->A, &p->B);
        *d = (int)floor(param(info, params, "delay") / 0.1 + 0.5);    /* Math.round */
        if (*d > HW_MAX_DELAY) *d = HW_MAX_DELAY;
        if (*d < 0) *d = 0;
        break;
    case HW_PLANT_CS3: {
        const double NUM0 = 0.77248, NUM1 = -0.1727, DEN0 = 3.1, DEN1 = -1.0;
        double direct = NUM0 / DEN0;
        double a = (-DEN1 / DEN0) * param(info, params, "pole");
        double c = ((NUM1 - direct * DEN1) / DEN0) * param(info, params, "K");
        discretise(a, c, 1.0, &p->A, &p->B);
        break;
    }
    case HW_PLANT_PENDULUM:
        p->mPole = param(info, params, "mPole");
        p->length = param(info, params, "length");
        p->mCart = param(info, params, "mCart");
        p->friction = param(info, params, "friction");
        break;
    }
}

static void plant_init(hw_plant_t *p, const hw_proc_t *info, const double *params)
{
    memset(p, 0, sizeof *p);
    plant_coeffs(p, info, params, &p->d);       /* y = 0, empty dead time, pendulum upright at rest */
}

static double plant_output(const hw_plant_t *p, const hw_proc_t *info)
{
    return info->plant == HW_PLANT_PENDULUM ? p->s[2] * DEG : p->y;
}

static void pend_deriv(const hw_plant_t *p, const double s[4], double F, double out[4])
{
    double v = s[1], phi = s[2], w = s[3];
    double M = p->mCart, m = p->mPole, l = p->length;
    double sn = sin(phi), cs = cos(phi);
    double temp = (F - p->friction * v + m * l * w * w * sn) / (M + m);
    double alpha = (GRAVITY * sn - cs * temp) / (l * (4.0 / 3.0 - (m * cs * cs) / (M + m)));
    double acc = temp - (m * l * alpha * cs) / (M + m);
    out[0] = v; out[1] = acc; out[2] = w; out[3] = alpha;
}

static void plant_step(hw_plant_t *p, const hw_proc_t *info, double u, double load)
{
    int i;
    if (info->plant == HW_PLANT_PENDULUM) {     /* one classic RK4 step, force held */
        double F = -u + load, h = info->dt;
        double k1[4], k2[4], k3[4], k4[4], t[4];
        pend_deriv(p, p->s, F, k1);
        for (i = 0; i < 4; i++) t[i] = p->s[i] + (h / 2) * k1[i];
        pend_deriv(p, t, F, k2);
        for (i = 0; i < 4; i++) t[i] = p->s[i] + (h / 2) * k2[i];
        pend_deriv(p, t, F, k3);
        for (i = 0; i < 4; i++) t[i] = p->s[i] + h * k3[i];
        pend_deriv(p, t, F, k4);
        for (i = 0; i < 4; i++) p->s[i] = p->s[i] + (h / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]);
        return;
    }
    {                                           /* y[k+1] = A y[k] + B (u[k-d] + load) */
        double u_delayed = u;
        if (p->d > 0) {
            u_delayed = p->pipe[0];
            memmove(p->pipe, p->pipe + 1, sizeof(double) * (size_t)(p->d - 1));
            p->pipe[p->d - 1] = u;
        }
        p->y = p->A * p->y + p->B * (u_delayed + load);
    }
}

static void plant_kick(hw_plant_t *p, const hw_proc_t *info, double amount)
{
    if (info->plant == HW_PLANT_PENDULUM) p->s[2] += amount / DEG;
    else p->y += amount;
}

/* live parameter change: the output and the inputs already in the dead time are kept */
static void plant_set_params(hw_plant_t *p, const hw_proc_t *info, const double *params)
{
    int d, n = p->d;
    plant_coeffs(p, info, params, &d);
    while (n < d) {                             /* hold the oldest input longer */
        double first = n ? p->pipe[0] : 0.0;
        memmove(p->pipe + 1, p->pipe, sizeof(double) * (size_t)n);
        p->pipe[0] = first;
        n++;
    }
    while (n > d) {                             /* drop the oldest */
        memmove(p->pipe, p->pipe + 1, sizeof(double) * (size_t)(n - 1));
        n--;
    }
    p->d = d;
}

/* ===== the metrics (metrics.js) ===== */
static void metrics_begin(hw_metrics_t *m, const hw_proc_t *info, int kind, uint32_t k, double t, double r, double step)
{
    hw_segment_t *s = &m->s;
    memset(s, 0, sizeof *s);
    s->kind = kind;
    s->k0 = k;
    s->t0 = t;
    s->r = r;
    s->step = step;
    s->band = 0.02 * (step != 0.0 ? fabs(step) : info->test_step);
    s->dir = step > 0 ? 1.0 : (step < 0 ? -1.0 : 1.0);
    s->has_peak = 0;
    s->last_outside = -1;
    s->rise10 = s->rise90 = -1;
    s->inside = 1;
    s->y0 = r - step;
}

static void metrics_init(hw_metrics_t *m, const hw_proc_t *info)
{
    m->tot_iae = m->tot_ise = m->effort = m->u_prev = 0.0;
    m->has_u_prev = 0;
    metrics_begin(m, info, HW_SEG_START, 0, 0.0, 0.0, 0.0);
}

static void metrics_add(hw_metrics_t *m, const hw_proc_t *info, uint32_t k, double r, double y, double u)
{
    hw_segment_t *s = &m->s;
    double dt = info->dt, e = r - y;
    s->iae += fabs(e) * dt;
    s->ise += e * e * dt;
    s->n += 1;
    m->tot_iae += fabs(e) * dt;
    m->tot_ise += e * e * dt;
    if (m->has_u_prev && isfinite(u)) m->effort += fabs(u - m->u_prev);
    if (isfinite(u)) { m->u_prev = u; m->has_u_prev = 1; }
    s->inside = fabs(e) <= s->band;
    if (!s->inside) s->last_outside = k;
    if (fabs(e) > s->max_dev) s->max_dev = fabs(e);
    if (!s->has_peak) { s->peak = y; s->has_peak = 1; }
    else s->peak = s->dir > 0 ? (y > s->peak ? y : s->peak) : (y < s->peak ? y : s->peak);
    if (s->kind == HW_SEG_SETPOINT && s->step != 0.0) {
        double frac = (y - s->y0) / s->step;
        if (s->rise10 < 0 && frac >= 0.1) s->rise10 = k;
        if (s->rise90 < 0 && frac >= 0.9) s->rise90 = k;
    }
}

void hw_metrics_snapshot(const hw_metrics_t *m, double dt, hw_snapshot_t *o)
{
    const hw_segment_t *s = &m->s;
    int is_step = s->kind == HW_SEG_SETPOINT && s->step != 0.0;
    o->kind = s->kind;
    o->start = s->t0;
    o->elapsed = s->n * dt;
    o->step = s->step;
    o->overshoot = (is_step && s->has_peak) ? fmax(0.0, ((s->peak - s->r) / s->step) * 100.0) : NAN;
    o->peak_deviation = s->max_dev;
    o->rise_time = (is_step && s->rise10 >= 0 && s->rise90 >= 0) ? (double)(s->rise90 - s->rise10) * dt : NAN;
    o->settling = s->last_outside < 0 ? 0.0 : (double)(s->last_outside + 1 - (int64_t)s->k0) * dt;
    o->settled = s->inside;
    o->iae = s->iae;
    o->ise = s->ise;
    o->tot_iae = m->tot_iae;
    o->tot_ise = m->tot_ise;
    o->effort = m->effort;
}

/* ===== one controlled plant: the main run or the twin (sim.js Lane) ===== */
static void lane_set_controller(hw_lane_t *l, int ctrl) { l->ctrl = ctrl; l->until_decision = 0; }

static void lane_init(hw_lane_t *l, const hw_sim_t *s, int ctrl)
{
    memset(l, 0, sizeof *l);
    plant_init(&l->plant, s->info, s->params);
    pid_reset(&l->pid);
    metrics_init(&l->metrics, s->info);
    lane_set_controller(l, ctrl);
    l->y_seen_prev = 0.0;
    l->ran_away = 0;
}

static hw_gains_t decide(const hw_sim_t *s, int ctrl, const double obs[3])
{
    hw_gains_t g;
    if (ctrl == HW_CTRL_RL && s->info->agent) {
        double action[4];
        hw_policy(s->info->agent, obs, action);
        g = hw_action_to_gains(s->info->agent, action);
    } else {                                    /* the fixed PID (also "rl" when there is no model) */
        g.Kp = s->fixed[0];
        g.tau_i = s->fixed[1];
        g.tau_d = s->fixed[2];
        g.b = s->fixed[3];
    }
    g.Ki = g.Kp / (g.tau_i + 0.01);
    g.Kd = g.Kp * g.tau_d;
    return g;
}

static void lane_sample(hw_lane_t *l, const hw_sim_t *s, uint32_t k, double r, double noise, double load)
{
    const hw_proc_t *info = s->info;
    double y = plant_output(&l->plant, info);
    double y_seen = y + noise, u, y_next;
    int decided = 0;
    if (l->until_decision == 0) {
        double obs[3];
        obs[0] = r; obs[1] = y_seen; obs[2] = l->y_seen_prev;
        l->g = decide(s, l->ctrl, obs);
        decided = 1;
    }
    l->until_decision = (l->until_decision + 1) % info->action_repeat;
    u = pid_control(&l->pid, info->dt, info->u_limit, r, y_seen, &l->g);
    metrics_add(&l->metrics, info, k, r, y, u);
    l->last_y = y;
    l->last_y_seen = y_seen;
    l->last_u = u;
    l->last_decided = decided;
    memcpy(l->last_state, l->plant.s, sizeof l->last_state);
    plant_step(&l->plant, info, u, load);
    l->y_seen_prev = y_seen;
    y_next = plant_output(&l->plant, info);
    if (!isfinite(y_next) || fabs(y_next) > info->y_limit) l->ran_away = 1;
}

/* ===== reproducible Gaussian noise: mulberry32 + Box-Muller, as sim.js ===== */
static double uni(uint32_t *state)
{
    uint32_t t;
    *state += 0x6d2b79f5u;
    t = *state;
    t = (t ^ (t >> 15)) * (t | 1u);
    t ^= t + (t ^ (t >> 7)) * (t | 61u);
    return (double)(t ^ (t >> 14)) / 4294967296.0;
}

static double gauss(uint32_t *state)
{
    double u1 = uni(state);
    if (u1 == 0.0) u1 = 1e-12;
    return sqrt(-2.0 * log(u1)) * cos(2.0 * M_PI * uni(state));
}

/* ===== the sim (sim.js Sim) ===== */
static uint32_t seed_of(const hw_sim_t *s) { return s->rng_seed; }
static int in_trained_phase(const hw_sim_t *s);

void hw_sim_init(hw_sim_t *s, const hw_proc_t *info, int ctrl, int compare, uint32_t seed)
{
    int i;
    memset(s, 0, sizeof *s);
    s->info = info;
    for (i = 0; i < info->n_params; i++) s->params[i] = info->params[i].def;
    for (i = 0; i < 4; i++) s->fixed[i] = info->fixed[i];
    s->rng_seed = seed;
    s->main.ctrl = ctrl;
    s->has_twin = compare;
    hw_sim_reset(s, 0, 0.0);
}

void hw_sim_reset(hw_sim_t *s, int has_setpoint, double setpoint)
{
    int ctrl = s->main.ctrl;
    if (s->has_pending) s->setpoint = s->pending;
    s->has_pending = 0;
    if (has_setpoint) s->setpoint = setpoint;
    s->k = 0;
    s->acc = 0.0;
    s->load = 0.0;
    s->impulse_left = 0;
    s->impulse_amount = 0.0;
    s->ran_away = 0;
    s->rng = seed_of(s);
    lane_init(&s->main, s, ctrl);
    if (s->has_twin) lane_init(&s->twin, s, 1 - ctrl);
    if (s->setpoint != 0.0) {                   /* replay the step test: one sample at rest, then the step */
        double sp = s->setpoint;
        s->setpoint = 0.0;
        hw_sim_step(s, NULL);
        hw_sim_set_setpoint_now(s, sp);
    }
}

int hw_sim_step(hw_sim_t *s, hw_sample_t *o)
{
    const hw_proc_t *info = s->info;
    uint32_t k = s->k;
    double noise, load, r = s->setpoint;
    if (s->ran_away) return 0;
    if (s->has_pending && in_trained_phase(s)) {
        hw_sim_set_setpoint_now(s, s->pending);
        r = s->setpoint;
    }
    noise = s->noise > 0 ? s->noise * gauss(&s->rng) : 0.0;
    load = s->load + (s->impulse_left > 0 ? s->impulse_amount : 0.0);
    if (s->impulse_left > 0) s->impulse_left -= 1;
    lane_sample(&s->main, s, k, r, noise, load);
    if (s->has_twin && !s->twin.ran_away) lane_sample(&s->twin, s, k, r, noise, load);
    if (o) {
        const hw_lane_t *m = &s->main, *t = &s->twin;
        o->k = k;
        o->t = k * info->dt;
        o->r = r;
        o->y = m->last_y;
        o->y_seen = m->last_y_seen;
        o->u = m->last_u;
        o->load = load;
        o->Kp = m->g.Kp;
        o->tau_i = m->g.tau_i;
        o->tau_d = m->g.tau_d;
        o->b = m->g.b;
        o->decided = m->last_decided;
        o->ctrl = m->ctrl;
        o->ran_away = m->ran_away;
        memcpy(o->state, m->last_state, sizeof o->state);
        o->has_twin = s->has_twin;
        if (s->has_twin) {
            o->twin_y = t->last_y;
            o->twin_u = t->last_u;
            o->twin_Kp = t->g.Kp;
            o->twin_tau_i = t->g.tau_i;
            o->twin_tau_d = t->g.tau_d;
            o->twin_b = t->g.b;
            o->twin_ran_away = t->ran_away;
            memcpy(o->twin_state, t->last_state, sizeof o->twin_state);
        }
    }
    s->k = k + 1;
    s->ran_away = s->main.ran_away;
    return 1;
}

static void begin_all(hw_sim_t *s, int kind, double r, double step)
{
    double t = s->k * s->info->dt;
    metrics_begin(&s->main.metrics, s->info, kind, s->k, t, r, step);
    if (s->has_twin) metrics_begin(&s->twin.metrics, s->info, kind, s->k, t, r, step);
}

static int in_trained_phase(const hw_sim_t *s)
{
    return s->main.until_decision == 1 % s->info->action_repeat;
}

void hw_sim_set_setpoint(hw_sim_t *s, double v)
{
    if (!in_trained_phase(s)) {
        s->has_pending = 1;
        s->pending = v;
        return;
    }
    hw_sim_set_setpoint_now(s, v);
}

void hw_sim_set_setpoint_now(hw_sim_t *s, double v)
{
    double step = v - s->setpoint;
    s->has_pending = 0;
    s->setpoint = v;
    begin_all(s, HW_SEG_SETPOINT, v, step);
}

void hw_sim_kick(hw_sim_t *s, double amount)
{
    plant_kick(&s->main.plant, s->info, amount);
    if (s->has_twin) plant_kick(&s->twin.plant, s->info, amount);
    begin_all(s, HW_SEG_DISTURBANCE, s->setpoint, 0.0);
}

int hw_sim_tap(hw_sim_t *s, double amount)
{
    if (s->info->plant != HW_PLANT_PENDULUM) return 0;
    s->main.plant.s[3] += amount / DEG;
    if (s->has_twin) s->twin.plant.s[3] += amount / DEG;
    begin_all(s, HW_SEG_DISTURBANCE, s->setpoint, 0.0);
    return 1;
}

void hw_sim_impulse(hw_sim_t *s, double amount, double seconds)
{
    double sec = seconds > 0 ? seconds
               : (s->info->impulse_seconds > 0 ? s->info->impulse_seconds : (s->info->dt >= 1 ? 5.0 : 0.5));
    long n = (long)floor(sec / s->info->dt + 0.5);
    s->impulse_amount = amount;
    s->impulse_left = n < 1 ? 1 : (int)n;
    begin_all(s, HW_SEG_DISTURBANCE, s->setpoint, 0.0);
}

void hw_sim_set_load(hw_sim_t *s, double amount)
{
    s->load = amount;
    begin_all(s, HW_SEG_DISTURBANCE, s->setpoint, 0.0);
}

void hw_sim_set_noise(hw_sim_t *s, double std) { s->noise = (std > 0 && isfinite(std)) ? std : 0.0; }

int hw_sim_set_param(hw_sim_t *s, int index, double value)
{
    if (index < 0 || index >= s->info->n_params || !isfinite(value)) return 0;
    s->params[index] = value;
    plant_set_params(&s->main.plant, s->info, s->params);
    if (s->has_twin) plant_set_params(&s->twin.plant, s->info, s->params);
    return 1;
}

void hw_sim_reset_params(hw_sim_t *s)
{
    int i;
    for (i = 0; i < s->info->n_params; i++) s->params[i] = s->info->params[i].def;
    plant_set_params(&s->main.plant, s->info, s->params);
    if (s->has_twin) plant_set_params(&s->twin.plant, s->info, s->params);
}

void hw_sim_set_controller(hw_sim_t *s, int ctrl)
{
    lane_set_controller(&s->main, ctrl);
    if (s->has_twin) lane_set_controller(&s->twin, 1 - ctrl);
}

void hw_sim_set_fixed_gains(hw_sim_t *s, double Kp, double tau_i, double tau_d)
{
    s->fixed[0] = Kp;
    s->fixed[1] = tau_i;
    s->fixed[2] = tau_d;
    lane_set_controller(&s->main, s->main.ctrl);
    if (s->has_twin) lane_set_controller(&s->twin, s->twin.ctrl);
}

void hw_sim_set_compare(hw_sim_t *s, int on)
{
    if (on && !s->has_twin) {                   /* the twin starts from the main run's state */
        s->twin = s->main;
        lane_set_controller(&s->twin, 1 - s->main.ctrl);
        s->has_twin = 1;
    }
    if (!on) s->has_twin = 0;
}

/* ===== the engine's runStepTest ===== */
hw_step_result_t hw_step_test(const hw_proc_t *info, int ctrl, int samples, double *y_log)
{
    static hw_sim_t s;                          /* static: keeps the stack small on the chip */
    hw_sample_t smp;
    hw_snapshot_t snap;
    hw_step_result_t res;
    int i, n = 0;
    hw_sim_init(&s, info, ctrl, 0, 1);
    hw_sim_step(&s, &smp);                      /* the last warm-up sample, setpoint still 0 */
    if (y_log) y_log[n++] = smp.y;
    hw_sim_set_setpoint_now(&s, info->test_step);
    for (i = 0; i < samples && !s.ran_away; i++) {
        hw_sim_step(&s, &smp);
        if (y_log) y_log[n++] = smp.y;
    }
    hw_metrics_snapshot(&s.main.metrics, info->dt, &snap);
    res.overshoot = snap.overshoot;
    res.settling = snap.settling;
    res.ise = snap.ise;
    res.iae = snap.iae;
    res.ran_away = s.ran_away;
    return res;
}

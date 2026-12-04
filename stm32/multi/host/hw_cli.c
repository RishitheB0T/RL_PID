/* hw_cli.c : drives the C simulation from text commands on stdin (used by verify_multi.py)
 *   sim <id> <ctrl 0|1> <compare 0|1> <seed>      start a new sim of process <id>
 *   step <n>                                       n samples; prints one "s ..." line per sample
 *   setpoint|kick|tap|load|noise <v>   impulse <amount> <seconds>   param <key> <v>
 *   controller <0|1>   compare <0|1>   fixed <Kp> <tau_i> <tau_d>   reset   resetparams
 *   metrics                                        prints the live metrics ("m ...")
 *   steptest <id> <ctrl>                           the engine's runStepTest ("t ...")
 */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "hw_core.h"

static const hw_proc_t *find(const char *id)
{
    for (int i = 0; i < HW_N_PROCS; i++) if (strcmp(HW_PROCS[i].id, id) == 0) return &HW_PROCS[i];
    fprintf(stderr, "unknown process %s\n", id);
    exit(1);
}

int main(void)
{
    static hw_sim_t s;
    char cmd[64], a[64];
    double v, w, x;
    int i, n, c, cmp;
    unsigned seed;
    hw_sample_t o;
    while (scanf("%63s", cmd) == 1) {
        if (!strcmp(cmd, "sim")) { scanf("%63s %d %d %u", a, &c, &cmp, &seed); hw_sim_init(&s, find(a), c, cmp, seed); }
        else if (!strcmp(cmd, "step")) {
            scanf("%d", &n);
            for (i = 0; i < n; i++) {
                if (!hw_sim_step(&s, &o)) break;
                printf("s %u %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n",
                       o.k, o.r, o.y, o.y_seen, o.u, o.load, o.Kp, o.tau_i, o.tau_d, o.decided,
                       o.has_twin ? o.twin_y : 0.0 / 0.0, o.has_twin ? o.twin_u : 0.0 / 0.0,
                       o.has_twin ? o.twin_Kp : 0.0 / 0.0, o.state[0], o.state[2],
                       o.b, o.has_twin ? o.twin_b : 0.0 / 0.0);
            }
        }
        else if (!strcmp(cmd, "setpoint")) { scanf("%lf", &v); hw_sim_set_setpoint(&s, v); }
        else if (!strcmp(cmd, "setpointnow")) { scanf("%lf", &v); hw_sim_set_setpoint_now(&s, v); }
        else if (!strcmp(cmd, "kick")) { scanf("%lf", &v); hw_sim_kick(&s, v); }
        else if (!strcmp(cmd, "tap")) { scanf("%lf", &v); hw_sim_tap(&s, v); }
        else if (!strcmp(cmd, "load")) { scanf("%lf", &v); hw_sim_set_load(&s, v); }
        else if (!strcmp(cmd, "noise")) { scanf("%lf", &v); hw_sim_set_noise(&s, v); }
        else if (!strcmp(cmd, "impulse")) { scanf("%lf %lf", &v, &w); hw_sim_impulse(&s, v, w); }
        else if (!strcmp(cmd, "param")) {
            scanf("%63s %lf", a, &v);
            for (i = 0; i < s.info->n_params; i++) if (!strcmp(s.info->params[i].key, a)) hw_sim_set_param(&s, i, v);
        }
        else if (!strcmp(cmd, "controller")) { scanf("%d", &c); hw_sim_set_controller(&s, c); }
        else if (!strcmp(cmd, "compare")) { scanf("%d", &c); hw_sim_set_compare(&s, c); }
        else if (!strcmp(cmd, "fixed")) { scanf("%lf %lf %lf", &v, &w, &x); hw_sim_set_fixed_gains(&s, v, w, x); }
        else if (!strcmp(cmd, "reset")) hw_sim_reset(&s, 0, 0);
        else if (!strcmp(cmd, "resetparams")) hw_sim_reset_params(&s);
        else if (!strcmp(cmd, "metrics")) {
            hw_snapshot_t m;
            hw_metrics_snapshot(&s.main.metrics, s.info->dt, &m);
            printf("m %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g %d %.17g %.17g %.17g %.17g %.17g\n", m.kind, m.start,
                   m.elapsed, m.step, m.overshoot, m.peak_deviation, m.rise_time, m.settling, m.settled, m.iae, m.ise,
                   m.tot_iae, m.tot_ise, m.effort);
        }
        else if (!strcmp(cmd, "steptest")) {
            scanf("%63s %d", a, &c);
            hw_step_result_t r = hw_step_test(find(a), c, 200, NULL);
            printf("t %.17g %.17g %.17g %.17g %d\n", r.overshoot, r.settling, r.ise, r.iae, r.ran_away);
        }
        fflush(stdout);
    }
    return 0;
}

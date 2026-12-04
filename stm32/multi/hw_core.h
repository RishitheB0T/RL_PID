/* hw_core.h : all four showcase processes with their trained agents, in plain C (no hardware code)
 * -----------------------------------------------------------------------------
 * A line-by-line port of the browser engine (showcase/engine/sim.js, pid.js, agent.js, plants.js,
 * pendulum.js, metrics.js), so the board, the browser and Python all compute the same thing:
 *   - one hw_sim_t per process (CS1, CS2, CS3, inverted pendulum), each with its own plant, PID,
 *     trained network and live metrics; switching between them is instant because every sim keeps
 *     its state while it is not stepped;
 *   - an optional "twin": the same plant run in lock-step by the other controller (RL agent vs the
 *     best fixed PID), with the same setpoints, disturbances and noise.
 * The process descriptions and network weights are in hw_models.c, written by export_models_c.py
 * from showcase/models/<case>.json. The same files compile on the STM32 (Cortex-M4F) and on a PC.
 * Plant, PID and metrics use double like the engine and Python; the network uses float like
 * PyTorch (and the Cortex-M4 FPU).
 * -----------------------------------------------------------------------------
 */
#ifndef HW_CORE_H
#define HW_CORE_H

#include <stdint.h>

#define HW_MAX_PARAMS 4
#define HW_MAX_DELAY  32          /* longest dead time, in samples */
#define HW_MAX_LAYERS 4
#define HW_MAX_WIDTH  64          /* widest network layer */

/* ===== what export_models_c.py writes (hw_models.c) ===== */
typedef struct {
    const float *W;               /* [n_out][n_in], torch layout */
    const float *b;               /* [n_out] */
    int n_in, n_out;
    int tanh_act;                 /* 1 = tanh, 0 = linear */
} hw_layer_t;

typedef struct {
    const char *name;             /* e.g. "improved_v6b_seed2" */
    double obs_mean[3], obs_var[3], obs_eps, obs_clip;   /* VecNormalize input scaling */
    int n_layers;
    hw_layer_t layers[HW_MAX_LAYERS];
    double action_lo, action_hi;  /* the action is clipped to this before the gain mapping */
    int gain_anchor;              /* 1 = improved_v6 mapping around the anchor PID, 0 = linear */
    double anchor[3], td_span, kp_factor, ti_factor;     /* anchor mapping */
    double low[4], high[4];                               /* linear mapping */
    double b_low, b_high;         /* 4th output (if any): setpoint weight b = b_low + (a4 + 1)/2 * (b_high - b_low) */
} hw_agent_t;

typedef struct {
    const char *key;              /* the engine's parameter name, e.g. "a", "K", "delay", "mPole" */
    double min, max, def;
} hw_param_t;

enum { HW_PLANT_CS1 = 0, HW_PLANT_CS2 = 1, HW_PLANT_CS3 = 2, HW_PLANT_PENDULUM = 3 };

typedef struct {
    const char *id;               /* "cs1" | "cs2" | "cs3" | "pendulum" (the engine's ids) */
    int plant;                    /* HW_PLANT_... */
    double dt, u_limit, y_limit;
    int action_repeat;
    double test_step;             /* size of the standard step test */
    double default_speed;         /* sim-seconds per wall-second suggested by the engine */
    double impulse_seconds;       /* <= 0: the engine's default (0.5 s, or 5 samples when dt >= 1) */
    int n_params;
    hw_param_t params[HW_MAX_PARAMS];
    double dist_kick, dist_tap, dist_impulse, dist_load;  /* default disturbance sizes */
    double fixed[4];              /* best fixed PID: Kp, tau_i, tau_d, setpoint weight b (1 = plain PID) */
    double expected[4];           /* Python step test: overshoot %, settling, ISE, IAE */
    int has_expected;
    const hw_agent_t *agent;      /* NULL = no trained model yet: both controllers are the fixed PID */
} hw_proc_t;

extern const hw_proc_t HW_PROCS[];
extern const int HW_N_PROCS;

/* ===== the simulation ===== */
typedef struct {
    double y;                     /* first order: output */
    double pipe[HW_MAX_DELAY];    /* first order: inputs travelling through the dead time, oldest first */
    int d;
    double A, B;
    double s[4];                  /* pendulum: x, v, phi (rad), w */
    double mPole, length, mCart, friction;
} hw_plant_t;

typedef struct { double integral, y_prev; int has_prev; } hw_pid_t;

enum { HW_SEG_START = 0, HW_SEG_SETPOINT = 1, HW_SEG_DISTURBANCE = 2 };

typedef struct {
    int kind;
    uint32_t k0;
    double t0, r, step, band, dir, peak, max_dev, iae, ise, y0;
    int has_peak, inside;
    int64_t last_outside, rise10, rise90;   /* -1 = not yet */
    uint32_t n;
} hw_segment_t;

typedef struct {
    hw_segment_t s;
    double tot_iae, tot_ise, effort, u_prev;
    int has_u_prev;
} hw_metrics_t;

typedef struct {                  /* metrics.js snapshot(); NaN = null */
    int kind, settled;
    double start, elapsed, step, overshoot, peak_deviation, rise_time, settling, iae, ise;
    double tot_iae, tot_ise, effort;
} hw_snapshot_t;

typedef struct { double Kp, tau_i, tau_d, b, Ki, Kd; } hw_gains_t;

enum { HW_CTRL_RL = 0, HW_CTRL_FIXED = 1 };

typedef struct {
    hw_plant_t plant;
    hw_pid_t pid;
    hw_metrics_t metrics;
    int ctrl;                     /* HW_CTRL_RL | HW_CTRL_FIXED */
    int until_decision;
    double y_seen_prev;
    int ran_away;
    hw_gains_t g;
    double last_y, last_y_seen, last_u;
    int last_decided;
    double last_state[4];         /* pendulum state at the start of the last sample */
} hw_lane_t;

typedef struct {
    const hw_proc_t *info;
    double params[HW_MAX_PARAMS];
    double fixed[4];              /* the fixed PID in use (setFixedGains): Kp, tau_i, tau_d, b */
    double noise, load, setpoint, impulse_amount;
    int impulse_left;
    uint32_t k;
    int ran_away;
    hw_lane_t main, twin;
    int has_twin;
    uint32_t rng, rng_seed;       /* mulberry32 state, and the seed a reset returns to */
    double acc;                   /* fractional samples for real-time pacing */
    int has_pending;              /* a setpoint change waiting for the agent's trained phase */
    double pending;
} hw_sim_t;

typedef struct {                  /* one sample, as the engine's Sample */
    uint32_t k;
    double t, r, y, y_seen, u, load, Kp, tau_i, tau_d, b;   /* b = setpoint weight */
    int decided, ctrl, ran_away;
    int has_twin, twin_ran_away;
    double twin_y, twin_u, twin_Kp, twin_tau_i, twin_tau_d, twin_b;
    double state[4], twin_state[4];   /* pendulum only */
} hw_sample_t;

/* the network: observation -> gains (agent.js makeAgent) */
void hw_policy(const hw_agent_t *a, const double obs[3], double action[4]);
hw_gains_t hw_action_to_gains(const hw_agent_t *a, const double action[4]);

/* the sim (sim.js Sim) */
void hw_sim_init(hw_sim_t *s, const hw_proc_t *info, int ctrl, int compare, uint32_t seed);
int  hw_sim_step(hw_sim_t *s, hw_sample_t *out);         /* one sample (returns 1); after a run-away nothing happens (returns 0) */
void hw_sim_reset(hw_sim_t *s, int has_setpoint, double setpoint);
/* new setpoint, as sim.js setSetpoint: it waits (at most action_repeat - 1 samples) until the phase
 * of the decision cycle the agent was trained with; hw_sim_set_setpoint_now applies it at once */
void hw_sim_set_setpoint(hw_sim_t *s, double v);
void hw_sim_set_setpoint_now(hw_sim_t *s, double v);
void hw_sim_kick(hw_sim_t *s, double amount);
int  hw_sim_tap(hw_sim_t *s, double amount);              /* pendulum only; returns 0 otherwise */
void hw_sim_impulse(hw_sim_t *s, double amount, double seconds);   /* seconds <= 0: default */
void hw_sim_set_load(hw_sim_t *s, double amount);
void hw_sim_set_noise(hw_sim_t *s, double std);
int  hw_sim_set_param(hw_sim_t *s, int index, double value);
void hw_sim_reset_params(hw_sim_t *s);
void hw_sim_set_controller(hw_sim_t *s, int ctrl);
void hw_sim_set_fixed_gains(hw_sim_t *s, double Kp, double tau_i, double tau_d);
void hw_sim_set_compare(hw_sim_t *s, int on);
void hw_metrics_snapshot(const hw_metrics_t *m, double dt, hw_snapshot_t *out);

/* the engine's runStepTest: 0 -> test_step from rest, scored over `samples` samples */
typedef struct { double overshoot, settling, ise, iae; int ran_away; } hw_step_result_t;
hw_step_result_t hw_step_test(const hw_proc_t *info, int ctrl, int samples, double *y_log);

#endif /* HW_CORE_H */

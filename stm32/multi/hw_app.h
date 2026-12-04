/* hw_app.h : the multi-agent program, independent of the hardware
 * -----------------------------------------------------------------------------
 * Runs the four sims of hw_core.h in real time and talks to the PC through ONE block of RAM,
 * `hw_shared`, which the PC reads and writes over the ST-LINK debug cable (SWD) while the program
 * runs - no serial port needed. stm32/multi/bridge reads it and serves it to the browser.
 *
 *   PC -> board  a mailbox: the PC writes cmd, cmd_proc, cmd_i, cmd_f[], then increments cmd_seq;
 *                the board carries the command out between two samples and copies cmd_seq to
 *                ack_seq (ack_result = 0 ok, < 0 error; ack_k = sample index it took effect at).
 *   board -> PC  status of every process (written under status_seq: odd = being written), and a
 *                ring of the last HW_RING_LEN samples; write_count = samples written so far
 *                (the newest is ring[(write_count - 1) % HW_RING_LEN]).
 * Every field is 4 bytes, so the layout is the same on the Cortex-M4 and on a PC; the header
 * carries the sizes so the bridge can refuse a firmware whose layout it does not know.
 * main_multi.c (STM32) and the bridge's PC build (host/hw_host.c) call the same functions.
 * -----------------------------------------------------------------------------
 */
#ifndef HW_APP_H
#define HW_APP_H

#include <stdint.h>
#include "hw_core.h"

#define HW_MAGIC      0x57484C52u   /* "RLHW" */
#define HW_LAYOUT     2u      /* 2: setpoint weight b in the samples and the fixed PID */
#define HW_RING_LEN   256
#define HW_MAX_PROCS  4

enum {                              /* commands (cmd) */
    HW_CMD_PING = 1,
    HW_CMD_SWITCH = 2,              /* cmd_i = process index: make it the active one (instant) */
    HW_CMD_SETPOINT = 3,            /* f0 */
    HW_CMD_KICK = 4,                /* f0 = amount */
    HW_CMD_TAP = 5,                 /* f0 = deg/s (pendulum only) */
    HW_CMD_IMPULSE = 6,             /* f0 = amount, f1 = seconds (<= 0: default) */
    HW_CMD_LOAD = 7,                /* f0 */
    HW_CMD_NOISE = 8,               /* f0 = std */
    HW_CMD_PARAM = 9,               /* cmd_i = parameter index, f0 = value */
    HW_CMD_RESET_PARAMS = 10,
    HW_CMD_CONTROLLER = 11,         /* cmd_i = 0 RL agent, 1 fixed PID */
    HW_CMD_FIXED_GAINS = 12,        /* f0 Kp, f1 tau_i, f2 tau_d */
    HW_CMD_COMPARE = 13,            /* cmd_i = 0/1 */
    HW_CMD_RESET = 14,              /* cmd_i = 1: also set the setpoint to f0 */
    HW_CMD_SPEED = 15,              /* f0 = speed multiplier (on top of each process's default) */
    HW_CMD_PAUSE = 16,              /* cmd_i = 0/1 */
    HW_CMD_RUN_ALL = 17,            /* cmd_i = 0/1: step every process, not only the active one */
};
enum { HW_OK = 0, HW_ERR_UNKNOWN = -1, HW_ERR_PROC = -2, HW_ERR_ARG = -3 };

/* flags of a sample record */
#define HW_REC_DECIDED      0x01u   /* the controller picked new gains on this sample */
#define HW_REC_RAN_AWAY     0x02u
#define HW_REC_TWIN         0x04u   /* twin fields are valid */
#define HW_REC_TWIN_RAN_AWAY 0x08u
#define HW_REC_FIXED        0x10u   /* the main run uses the fixed PID (else the RL agent) */

typedef struct {                    /* one sample (the engine's Sample) - 25 words */
    uint32_t seq;                   /* = its position in the stream (0, 1, 2, ...) */
    uint32_t k;                     /* sample index of its process */
    uint16_t proc, flags;
    float r, y, y_seen, u, load, Kp, tau_i, tau_d;
    float twin_y, twin_u, twin_Kp, twin_tau_i, twin_tau_d;
    float x, theta;                 /* pendulum: cart position (m), tilt (rad) at the sample */
    float twin_x, twin_theta;
    float t;                        /* k * dt */
    float b, twin_b;                /* setpoint weight b of the PID: P = Kp (b r - y) */
} hw_record_t;

typedef struct {                    /* metrics.js snapshot, NaN = null - 14 words */
    float kind, start, elapsed, step, overshoot, peak_deviation, rise_time, settling, settled, iae, ise;
    float total_iae, total_ise, effort;
} hw_metrics_f_t;

#define HW_ST_RAN_AWAY  0x01u
#define HW_ST_COMPARE   0x02u
#define HW_ST_FIXED     0x04u
#define HW_ST_TWIN_RAN_AWAY 0x08u
typedef struct {                    /* live state of one process */
    uint32_t k, flags;
    float t, setpoint, noise, load;
    float params[HW_MAX_PARAMS];
    float fixed[4];                 /* fixed PID in use: Kp, tau_i, tau_d, b */
    float last_y, last_u;
    hw_metrics_f_t main, twin;
} hw_status_t;

typedef struct {                    /* what is on the chip, filled at start-up */
    char id[12];                    /* "cs1", "cs2", "cs3", "pendulum" */
    char agent[28];                 /* agent name, "" = no trained model (fixed PID only) */
    float dt, default_speed;
    uint32_t n_params;
    float step_rl[4], step_fixed[4];        /* step test ON THE CHIP: overshoot %, settling, ISE, IAE */
    uint32_t step_rl_completed, step_fixed_completed;
    float expected[4];                      /* the same test in Python (from the model file) */
    uint32_t policy_cycles;                 /* one network decision, CPU cycles (0 on a PC) */
} hw_info_t;

typedef struct {
    /* --- header (read once by the bridge) --- */
    uint32_t magic, layout, size, record_size, ring_len, n_procs, sysclk_hz;
    uint32_t info_size, status_size;
    uint32_t boot_done;             /* 1 once the start-up step tests are finished */
    /* --- heartbeat and load --- */
    uint32_t uptime_ms, loops;
    uint32_t cpu_load_permille;     /* share of the last second spent computing */
    uint32_t step_cycles_max;       /* slowest single sample (main + twin), CPU cycles */
    /* --- mailbox PC -> board --- */
    uint32_t cmd_seq, cmd;
    int32_t cmd_proc;               /* process index, -1 = the active one */
    int32_t cmd_i;
    float cmd_f[3];
    uint32_t ack_seq;
    int32_t ack_result;
    uint32_t ack_k;
    /* --- showcase state --- */
    uint32_t active, paused, run_all;
    float speed;
    uint32_t status_seq;
    hw_info_t info[HW_MAX_PROCS];
    hw_status_t status[HW_MAX_PROCS];
    /* --- the sample stream --- */
    uint32_t write_count;
    hw_record_t ring[HW_RING_LEN];
} hw_shared_t;

extern hw_shared_t hw_shared;
extern hw_sim_t hw_sims[HW_MAX_PROCS];

/* sysclk_hz and cycles (a free-running CPU cycle counter, may be NULL) are only for the timing */
void hw_app_init(uint32_t sysclk_hz, uint32_t (*cycles)(void));
void hw_app_poll(uint32_t now_ms);  /* call as often as possible: commands + real-time stepping */
void hw_app_next_process(void);     /* the board's button */

#endif /* HW_APP_H */

# cases/cs5.py : Case Study 5 - a ROTARY INVERTED PENDULUM (Furuta pendulum, QUBE-Servo 2 size)
# ---------------------------------------------------------------
# A motor turns a horizontal arm; a pendulum hangs from the arm's tip on a free hinge. Left alone,
# the upright pendulum falls (open-loop unstable, like CS1-CS4). The PID turns the arm (motor torque)
# to keep the pendulum at the wanted tilt angle - the rotary version of CS4's cart.
#
# Parameters and equations: the QUBE-Servo 2 rotary pendulum as modelled by Lee & Chang (2019), which
# takes the numbers from the Quanser QUBE-Servo 2 manual: arm 0.095 kg, 0.085 m; pendulum 0.024 kg,
# 0.129 m; ideal model, no friction. Our own choices: the motor is treated as a torque source limited to
# +-0.05 N.m, sample time 0.01 s (100 Hz).
#
# What is controlled: the pendulum's TILT ANGLE in degrees (one PID, one output - like CS1-CS4).
#   y  = tilt in degrees, 0 = upright.     u = motor torque on the arm in N.m (+u gives +tilt).
#   setpoint 0 = balance upright. As for the cart (CS4), a small tilt can only be held while the arm
#   keeps speeding up; the step test is "lean 3 degrees" held for 1 s.
# ---------------------------------------------------------------
import numpy as np

NAME = "CS5: rotary inverted pendulum (Furuta, QUBE-Servo 2 size)"

# ===== Plant parameters (Lee & Chang 2019, from the QUBE-Servo 2 manual) =====
G = 9.81
M1, L1, J1 = 0.095, 0.085, 5.72e-5      # arm: mass kg, length m, inertia kg.m^2
M2, L2, J2 = 0.024, 0.129, 3.33e-5      # pendulum: mass kg, length m, inertia kg.m^2
DEG = 180.0 / np.pi

# ===== Timing and limits =====
DT = 0.01
U_LIMIT = 0.05            # N.m (our choice, about what a small DC servo gives)
Y_LIMIT = 30.0            # |tilt| > 30 degrees = fallen
ACTION_REPEAT = 2
PLOT_TIME = 1.5

# ===== Setpoints (degrees) =====
WARMUP_STEPS = 10
HOLD_STEPS = 100          # 1 s per setpoint (the arm keeps speeding up while a tilt is held)
START_SETPOINT = 0.0
TEST_SETPOINT = 3.0
TRAIN_RANGE = (-3.5, 3.5)
TRAIN_STEPS = 3
VALIDATION_LEVELS = [[1.5], [3.5], [1.5, 3.0]]

# improved_v6r/v7: random pendulums in training (tests use the nominal one)
TRAIN_PARAMS = {"pend_mass": (0.016, 0.034), "pend_length": (0.10, 0.16), "arm_mass": (0.07, 0.13)}
VALIDATION_PARAMS = [{"pend_length": 0.105, "arm_mass": 0.075}, {"pend_length": 0.155, "arm_mass": 0.125},
                     {"pend_mass": 0.032, "arm_mass": 0.11}]

GRID = dict(Kp=np.linspace(0.0, 0.04, 41), tau_i=np.linspace(0.05, 2.05, 41),
            tau_d=np.linspace(0.0, 0.2, 41), b=np.linspace(0.0, 1.0, 21))

# Best fixed PID and best fixed 2-DOF PID from grid_search.py (results/cs5_fixed_gains.json)
ANCHOR_PID = (0.008, 0.25, 0.025)
ANCHOR_TD_SPAN = 0.025
ANCHOR_2DOF = (0.008, 0.5, 0.02, 0.9)

CLASSICAL = []
AUTHORS = None

ROBUSTNESS = [
    ("nominal",            0.0, {}),
    ("noise 0.1 deg",      0.1, {}),
    ("noise 0.5 deg",      0.5, {}),
    ("pend mass -20%",     0.0, {"pend_mass": 0.0192}),
    ("pend mass +20%",     0.0, {"pend_mass": 0.0288}),
    ("pend length -20%",   0.0, {"pend_length": 0.1032}),
    ("pend length +20%",   0.0, {"pend_length": 0.1548}),
    ("arm mass +50%",      0.0, {"arm_mass": 0.1425}),
]


def derivatives(state, tau, p):
    """Furuta pendulum (Lee & Chang 2019, eq. of motion M(q)q'' + C q' + G = [tau, 0]).
       state = (th, thd, al, ald): arm angle/rate, pendulum tilt/rate (rad, 0 = upright)."""
    th, thd, al, ald = state
    I10, I11, I12, I2, V0 = p
    s, c = np.sin(al), np.cos(al)
    m11 = I10 + I11 * s * s
    m12 = -I12 * c
    m22 = I2
    b1 = tau - 2.0 * I11 * s * c * thd * ald - I12 * s * ald * ald
    b2 = I11 * s * c * thd * thd + V0 * s
    det = m11 * m22 - m12 * m12
    thdd = (m22 * b1 - m12 * b2) / det
    aldd = (m11 * b2 - m12 * b1) / det
    return thd, thdd, ald, aldd


class Process:
    """Rotary pendulum, one RK4 step per sample (torque held). Output: tilt in degrees."""

    def __init__(self, arm_mass=M1, pend_mass=M2, pend_length=L2, gravity=G):
        J1 = arm_mass * L1 ** 2 / 12.0          # = 5.72e-5 kg.m^2 for the nominal arm
        J2 = pend_mass * pend_length ** 2 / 12.0  # = 3.33e-5 kg.m^2 for the nominal pendulum
        I10 = J1 + pend_mass * L1 ** 2
        I11 = pend_mass * pend_length ** 2 / 3.0
        I12 = pend_mass * L1 * pend_length / 2.0
        I2 = J2 + pend_mass * pend_length ** 2 / 4.0
        V0 = pend_mass * pend_length * gravity / 2.0
        self.p = (I10, I11, I12, I2, V0)
        self.load = 0.0          # extra torque on the arm (load disturbance)

    def reset(self):
        self.state = (0.0, 0.0, 0.0, 0.0)
        return self.output()

    def output(self):
        return self.state[2] * DEG

    def step(self, u):
        F = u + self.load
        s0 = self.state
        k1 = derivatives(s0, F, self.p)
        k2 = derivatives(tuple(a + 0.5 * DT * b for a, b in zip(s0, k1)), F, self.p)
        k3 = derivatives(tuple(a + 0.5 * DT * b for a, b in zip(s0, k2)), F, self.p)
        k4 = derivatives(tuple(a + DT * b for a, b in zip(s0, k3)), F, self.p)
        self.state = tuple(a + DT / 6.0 * (b1 + 2.0 * b2 + 2.0 * b3 + b4)
                           for a, b1, b2, b3, b4 in zip(s0, k1, k2, k3, k4))
        return self.output()

    def bump(self, amount):
        th, thd, al, ald = self.state
        self.state = (th, thd, al + amount / DEG, ald)
        return self.output()

    def tap(self, amount):
        th, thd, al, ald = self.state
        self.state = (th, thd, al, ald + amount / DEG)
        return self.output()

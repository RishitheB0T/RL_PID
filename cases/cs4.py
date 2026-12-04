# cases/cs4.py : Case Study 4 - an INVERTED PENDULUM on a cart (a pole balanced upright on a cart)
# ---------------------------------------------------------------
# The classic cart-pole: a pole is hinged on a cart that rolls on a straight track. Left alone, the
# pole falls over (open-loop unstable, like CS1-CS3, but now a real mechanical system and nonlinear).
# The PID pushes the cart left/right to keep the pole at the wanted tilt angle.
#
# Parameters and equations: the standard cart-pole benchmark (Barto, Sutton & Anderson 1983, the same
# numbers and equations as gymnasium's CartPole-v1): cart 1.0 kg, pole 0.1 kg, pole length 1.0 m
# (half-length 0.5 m), g = 9.8, no friction, force limited to +-10 N, sample time 0.02 s.
#
# What is controlled: the pole's TILT ANGLE in degrees (one PID, one output - like CS1-CS3).
#   y  = tilt angle in degrees, 0 = upright, POSITIVE = pole leaning RIGHT (towards +x)
#   u  = PID output in newtons; the force on the cart is  F = -u  (u > 0 pushes the cart LEFT).
#        Why the minus: to make the pole lean further right, the cart must move LEFT under it
#        (like moving your hand left to tip a broom on your palm to the right). With F = -u, a bigger u
#        gives a bigger y, so the normal PID (u = Kp * error + ...) works unchanged.
#   setpoint = the wanted tilt. 0 = balance upright. A small non-zero tilt can only be held while
#        the cart keeps accelerating (that is how a Segway drives: it leans to go), so the step test
#        is "lean 5 degrees right". The cart position never affects the tilt (no friction), so the
#        cart may drive far away; the showcase follows it with the camera.
# ---------------------------------------------------------------
import numpy as np

NAME = "CS4: inverted pendulum on a cart (cart-pole)"

# ===== Plant parameters (gymnasium CartPole-v1 / Barto et al. 1983) =====
GRAVITY = 9.8             # m/s^2
CART_MASS = 1.0           # kg
POLE_MASS = 0.1           # kg
POLE_HALF_LENGTH = 0.5    # m  (pivot to the pole's centre of mass; the pole is 1.0 m long)
DEG = 180.0 / np.pi       # radians -> degrees

# ===== Timing and limits =====
DT = 0.02                 # sample time in seconds (as CartPole-v1)
U_LIMIT = 10.0            # force (and PID integral) kept inside -10..+10 N (as CartPole-v1)
Y_LIMIT = 45.0            # |tilt| > 45 degrees = the pole has fallen: the run is stopped
ACTION_REPEAT = 2         # the agent chooses new gains every 2 samples (0.04 s)
PLOT_TIME = 3.0           # evaluate.py plots the first 3 s

# ===== Setpoints (tilt angles in degrees) =====
WARMUP_STEPS = 10         # 0.2 s upright before the first change
HOLD_STEPS = 200          # each setpoint is held for 200 samples (4 s)
START_SETPOINT = 0.0      # upright
TEST_SETPOINT = 5.0       # the step test: upright -> lean 5 degrees right
TRAIN_RANGE = (-10.0, 10.0)   # training: random tilts between 10 degrees left and 10 degrees right
TRAIN_STEPS = 3
# Validation tests (core/validation.py) at the same RELATIVE sizes as CS1-CS3 (0.5x, 1.5x, 0.8x -> 1.6x)
VALIDATION_LEVELS = [[2.5], [7.5], [4.0, 8.0]]

# ===== improved_v6r: every training run uses a randomly changed pendulum (tests use the nominal one) =====
TRAIN_PARAMS = {"pole_half_length": (0.3, 0.75), "pole_mass": (0.05, 0.2), "cart_mass": (0.6, 2.0)}
# The validation tests are also run on these changed pendulums (none of them is a robustness test case)
VALIDATION_PARAMS = [{"pole_half_length": 0.35, "cart_mass": 0.7}, {"pole_half_length": 0.7, "cart_mass": 1.8},
                     {"pole_mass": 0.18, "cart_mass": 1.3}]

# ===== Grid for grid_search.py (41 values each; Kp in N per degree) =====
# Upright balance needs Kp > about 0.19 N/degree (below that gravity wins). tau_i starts at 0.1 s:
# with tau_i = 0 the integral gain is 100 x Kp and the anchor mapping (tau_i0 * 3^a) could never move it.
# Kp stops at 8: above it the force saturates for errors under 1.25 degrees, the ISE improves by under 3 %
# and the ISE with 0.1-degree sensor noise gets worse (checked up to Kp = 12).
GRID = dict(Kp=np.linspace(0.0, 8.0, 41), tau_i=np.linspace(0.1, 4.1, 41),
            tau_d=np.linspace(0.0, 0.4, 41), b=np.linspace(0.0, 1.0, 21))

# ===== Anchor for improved_v6: the best fixed PID (Kp, tau_i, tau_d) from grid_search.py =====
# Slider 0 = exactly this PID; Kp can go to 1/2..2x, tau_i to 1/3..3x, tau_d by +-ANCHOR_TD_SPAN.
ANCHOR_PID = (8.0, 0.1, 0.08)
ANCHOR_TD_SPAN = 0.08
# improved_v7b: anchored on the best fixed 2-DOF PID from grid_search.py instead: (Kp, tau_i, tau_d, b).
# An agent that also chooses the setpoint weight b starts from the best fixed controller of the same form.
ANCHOR_2DOF = (8.0, 3.1, 0.06, 0.95)

# ===== Reference controllers =====
CLASSICAL = []            # the published rules of core/tuning_rules.py are for first-order processes only
AUTHORS = None            # not in the paper

# ===== Robustness scenarios: (name, sensor-noise std in degrees, changed process parameters) =====
ROBUSTNESS = [
    ("nominal",          0.0, {}),
    ("noise 0.1 deg",    0.1, {}),
    ("noise 0.5 deg",    0.5, {}),
    ("pole mass -20%",   0.0, {"pole_mass": 0.08}),
    ("pole mass +20%",   0.0, {"pole_mass": 0.12}),
    ("pole length -20%", 0.0, {"pole_half_length": 0.4}),
    ("pole length +20%", 0.0, {"pole_half_length": 0.6}),
    ("cart mass +50%",   0.0, {"cart_mass": 1.5}),
]


def derivatives(state, force, g, M, m, l):
    """The cart-pole equations (CartPole-v1, no friction). state = (x, v, phi, w):
       x cart position (m, + right), v cart speed, phi tilt (rad, + right), w tilt rate.
       Returns (dx, dv, dphi, dw)."""
    x, v, phi, w = state
    total = M + m
    s, c = np.sin(phi), np.cos(phi)
    temp = (force + m * l * w * w * s) / total
    alpha = (g * s - c * temp) / (l * (4.0 / 3.0 - m * c * c / total))     # angular acceleration
    acc = temp - m * l * alpha * c / total                                  # cart acceleration
    return v, acc, w, alpha


# ===== The process =====
class Process:
    """Cart-pole, integrated with ONE classical Runge-Kutta 4 step per sample (force held constant).
       Output: tilt in degrees (+ = leaning right). Input u in newtons, force on the cart F = -u + load.
       Works with numpy arrays of u (grid_search.py)."""

    def __init__(self, cart_mass=CART_MASS, pole_mass=POLE_MASS, pole_half_length=POLE_HALF_LENGTH,
                 gravity=GRAVITY):
        self.M, self.m, self.l, self.g = cart_mass, pole_mass, pole_half_length, gravity
        self.load = 0.0          # extra force on the cart in N (+ = right), a load disturbance; 0 in training

    def reset(self):
        """Upright and at rest, cart at x = 0. Returns the tilt at time 0."""
        self.state = (0.0, 0.0, 0.0, 0.0)
        return self.output()

    def output(self):
        return self.state[2] * DEG

    def step(self, u):
        """One sample of DT seconds with PID output u (force F = -u). Returns the new tilt in degrees."""
        F = -u + self.load
        p = (self.g, self.M, self.m, self.l)
        s0 = self.state
        k1 = derivatives(s0, F, *p)
        k2 = derivatives(tuple(a + 0.5 * DT * b for a, b in zip(s0, k1)), F, *p)
        k3 = derivatives(tuple(a + 0.5 * DT * b for a, b in zip(s0, k2)), F, *p)
        k4 = derivatives(tuple(a + DT * b for a, b in zip(s0, k3)), F, *p)
        self.state = tuple(a + DT / 6.0 * (b1 + 2.0 * b2 + 2.0 * b3 + b4)
                           for a, b1, b2, b3, b4 in zip(s0, k1, k2, k3, k4))
        return self.output()

    def bump(self, amount):
        """A sudden disturbance (live_demo.py): the tilt jumps by `amount` degrees. Returns the new tilt."""
        x, v, phi, w = self.state
        self.state = (x, v, phi + amount / DEG, w)
        return self.output()

    def tap(self, amount):
        """A tap on the pole (showcase): its tilt RATE jumps by `amount` degrees per second."""
        x, v, phi, w = self.state
        self.state = (x, v, phi, w + amount / DEG)
        return self.output()

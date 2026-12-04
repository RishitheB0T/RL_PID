# tests/test_cs4.py : checks of case study 4 (the inverted pendulum on a cart)
# ---------------------------------------------------------------
# Run from the project folder:   .\run -m unittest discover tests
# ---------------------------------------------------------------
import unittest
import numpy as np
from cases import load_case
from core.tools import fixed, run_test, score, completed

CS4 = load_case("cs4")


class TestCaseStudy4(unittest.TestCase):
    def test_upright_at_rest_stays_upright(self):
        """Upright, at rest and no force: nothing moves."""
        p = CS4.Process()
        p.reset()
        for _ in range(50):
            self.assertEqual(p.step(0.0), 0.0)

    def test_falls_without_control(self):
        """A 1-degree tilt grows on its own: open-loop unstable, fallen within 3 s."""
        p = CS4.Process()
        p.reset()
        p.bump(1.0)
        ys = [p.step(0.0) for _ in range(150)]
        self.assertGreater(ys[10], 1.0)
        self.assertGreater(max(ys), CS4.Y_LIMIT)

    def test_unstable_pole(self):
        """Small tilts grow like e^(p t), p = sqrt(g / (l (4/3 - m/(M+m)))) = 3.97 per second."""
        pole = np.sqrt(9.8 / (0.5 * (4 / 3 - 0.1 / 1.1)))
        p = CS4.Process()
        p.reset()
        p.bump(1e-4)
        p.tap(1e-4 * pole)                       # start on the growing mode only
        y = [p.step(0.0) for _ in range(50)]     # 1 s
        self.assertAlmostEqual(y[-1] / 1e-4, np.exp(pole * 1.0), delta=0.01 * np.exp(pole))

    def test_positive_u_tips_pole_right(self):
        """u > 0 pushes the cart LEFT (F = -u), so the tilt (+ = right) increases: a direct-acting process."""
        p = CS4.Process()
        p.reset()
        self.assertGreater(p.step(1.0), 0.0)
        self.assertLess(p.state[1], 0.0)          # cart moving left

    def test_matches_cartpole_euler_for_small_dt(self):
        """The RK4 step agrees with many tiny Euler steps of the same CartPole-v1 equations."""
        p = CS4.Process()
        p.reset()
        p.bump(3.0)
        s = np.array(p.state)
        for _ in range(2000):                     # 2000 Euler steps of 1e-5 s = one 0.02 s sample
            s = s + 1e-5 * np.array(CS4.derivatives(tuple(s), -2.0, 9.8, 1.0, 0.1, 0.5))
        p.step(2.0)
        np.testing.assert_allclose(p.state, s, atol=1e-6)

    def test_anchor_pid_balances(self):
        """The anchor (best fixed) PID completes the step test with the grid-search result."""
        env, _ = run_test(CS4, fixed(*CS4.ANCHOR_PID))
        self.assertTrue(completed(env))
        np.testing.assert_allclose(score(env), [15.9, 0.44, 1.816, 0.600], atol=0.06)

    def test_v7b_starts_at_2dof_pid(self):
        """improved_v7b: sliders (0, 0, 0, 2*b0 - 1), the untrained agent's output, give the best fixed 2-DOF PID."""
        from core.versions import VERSIONS, gain_ranges
        Kp, tau_i, tau_d, b0 = CS4.ANCHOR_2DOF
        gains = VERSIONS["improved_v7b"].to_gains([0, 0, 0, 2 * b0 - 1], gain_ranges("improved_v7b", CS4))
        np.testing.assert_allclose(gains, CS4.ANCHOR_2DOF, atol=1e-12)


if __name__ == "__main__":
    unittest.main()

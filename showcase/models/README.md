# Showcase models: format `rlpid-model/1`

One JSON file per process, `showcase/models/<case_id>.json`, read by the browser engine
(`showcase/engine/agent.js`). CS1-3 are written by `showcase/tools/export_models.py` (the same agents
as the STM32: CS1 `improved_v6b_seed2`, CS2/CS3 `improved_v6b_seed3`).

```jsonc
{
  "format": "rlpid-model/1",
  "case_id": "cs1",
  "case_name": "CS1: G(s) = 1/(s - 1)",
  "agent": "improved_v6b_seed2",
  "version": "improved_v6b",
  "obs": {                          // what the agent sees, and the VecNormalize input scaling
    "names": ["setpoint", "y_seen", "y_seen_prev"],
    "mean": [..], "var": [..],      // scaled input = clip((obs - mean) / sqrt(var + eps), -clip, clip)
    "eps": 1e-8, "clip": 10.0
  },
  "layers": [                       // policy network, applied in order: out = act(W · in + b)
    { "W": [[..]], "b": [..], "act": "tanh" },     // W is [outputs][inputs] (torch layout), float32 values
    { "W": [[..]], "b": [..], "act": "tanh" },
    { "W": [[..]], "b": [..], "act": "linear" }    // the action mean (deterministic action)
  ],
  "action_clip": [-1, 1],           // the action is clipped to this before the gain mapping
  "gain_map": {                     // sliders -> PID gains (core/versions.py: to_gains)
    "type": "anchor",               // Kp = Kp0 * kp_factor^a0, tau_i = tau_i0 * ti_factor^a1,
    "anchor": [10.5, 1.15, 0.0],    // tau_d = max(0, tau_d0 + a2 * td_span)
    "td_span": 0.05, "kp_factor": 2.0, "ti_factor": 3.0
    // optional: "b": {"type": "linear", "low": 0, "high": 1}  -> a 4th output sets the setpoint
    //           weight b = low + (a3 + 1)/2 * (high - low), used as P = Kp*(b*r - y)
  },                                // or {"type": "linear", "low": [..], "high": [..]}
  "pid": { "dt": 0.1, "u_limit": 100, "y_limit": 100, "action_repeat": 2,
           "ki": "Kp/(tau_i+0.01)", "kd": "Kp*tau_d" },
  "fixed_pid": { "Kp": 10.5, "tau_i": 1.15, "tau_d": 0.0 },   // the comparison controller
  "expected": { "overshoot": 15.07, "settling": 0.9, "ise": 0.106, "iae": 0.164, "completed": true }
}
```

A process may add its own blocks (the pendulum adds its plant and controller structure); the
engine ignores keys it does not know.

`ref/<case_id>.json` holds Python reference traces (the step test with the agent and with the
fixed PID, plus a scripted scenario with setpoint changes, a kick, a load disturbance and a
parameter change). `node showcase/engine/verify.mjs` checks the JS engine against them.

# 50-page project report (NIT Silchar UG EIE format)

- `edge_pc.py` – edge (STM32) vs PC study: PC compute time and timer jitter (measured), loop-latency simulation of all five processes (USB link delays are stated assumptions: 2 ms and 16 ms). Writes `edge_pc.json`.
- `pid_vs_rl.py` – classical PID vs RL-tuned PID on CS1–CS5 (step-test metrics and responses). Writes `pid_vs_rl.json`.
- `figs.py` – all new report figures into `figures/` (run from this folder's parent with `python report50/figs.py`).
- `report_src/` – Markdown sources and build tools of the report: `bash report_src/build.sh` (needs pandoc, LibreOffice, python-docx, matplotlib). Paths in `tools/prep.py` expect to be run from `report50/report_src`.
- CS5 (nonlinear second-order unstable SIMO process with rotary coupling) is `cases/cs5.py`; its agent is `runs/cs5/improved_v7b_seed0`.

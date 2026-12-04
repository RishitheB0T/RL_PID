# Showcase dashboard (showcase/ui)

The page you open is `showcase/index.html`. It is a plain static site: no build step, no server code.

## Run it

Browsers block JavaScript modules and model files opened straight from disk, so serve the
`showcase` folder with any small web server:

```
cd showcase
python -m http.server 8000
```

then open http://localhost:8000. On Windows you can double-click `showcase/run_showcase.bat`.
After the first load it works offline (only the fonts come from the internet, and it falls back
to system fonts without it).

## Using it

| Key | Does |
|---|---|
| 1 – 4 | switch process (the others stay paused exactly where you left them) |
| Space | pause / play |
| D, Shift+D | kick the output up / down |
| ↑ ↓ | setpoint up / down |
| R | restart the process from rest |
| T | auto tour: steps, kicks and switching, hands-free (good for a stand at an expo) |
| H | "how it works" diagram |

## Files

| file | what it is |
|---|---|
| `app.js` | the dashboard: controls, main loop, text panels, auto tour |
| `visuals.js` | the animation of each process (levitation, levitation with delay, reactor, cart-pole) |
| `chart.js` | the live strip charts and the sparklines in the tabs |
| `engine-adapter.js` | loads `showcase/engine` (the real trained agents); falls back per process |
| `mock-engine.js` | a stand-in with the same API, only used if the engine folder is missing |
| `styles.css` | the look |

Setpoint changes are applied one sample after the agent's decision, the same point in the
agent's 0.2 s decision cycle as in training and in the Python step test, so the live numbers
on the scoreboard match `results/cs*_evaluate.txt`.

# Viva demo script

A step-by-step script for showing the project live: first the browser showcase (everything simulated
in the browser), then the same four agents running on the STM32 board. About 12 to 15 minutes in all.
Each step says **what to do**, **what to say**, and **what they should see**. Section 5 covers what to do
if something goes wrong.

The numbers quoted here were checked on the real board and in the browser on 4 Dec 2026.

---

## 0. Before the viva

**Quick way (about 1 minute):** plug the board in, close STM32CubeIDE, then double-click
**`start_demo.bat`** in the project folder. A black "RL-PID bridge" window opens (leave it open; it
lists the four on-chip step tests), and after about 8 seconds your browser opens two tabs: the
showcase and the live board page. Then press F11. Do not also run `showcase\run_showcase.bat`: both
use port 8000.

**Step by step (the same thing by hand, if the quick way fails):**

1. **Plug the board in** with the mini-USB cable into the ST-LINK port (the top connector, labelled
   "USB ST-LINK"). The power and COM LEDs light, and after a second the green LED starts blinking.
2. **Close STM32CubeIDE** (or at least stop its debugger). Only one program can use the ST-LINK.
3. Open a terminal in the project folder (`Downloads\rlpid_step1\rlpid_clean`) and activate the venv:
   ```
   C:\Users\rishi_dcagco1\OneDrive\Desktop\rlpid\rlpid-env\Scripts\activate
   ```
4. **Only if you changed the firmware since the last flash:**
   ```
   stm32\multi\build.bat
   stm32\multi\flash.bat
   ```
   Wait for "Download verified successfully". Otherwise skip this: the board keeps its program.
5. **Start the bridge:**
   ```
   python stm32\multi\bridge\bridge.py
   ```
   It prints one line per process. Check that each one says the same number on the chip and in
   Python: CS1 15.1 %, CS2 83.2 %, CS3 25.1 %, pendulum 16.2 %. Leave this window open.
6. Open two browser tabs:
   - **http://localhost:8000/** : the browser showcase (the bridge serves it too, so you need no
     second server).
   - **http://localhost:8000/live/** : the live board page (it opens as http://localhost:8000/?board).
     It looks exactly like the showcase, but the data comes from the board. The green badge at the top
     right should read "STM32 · pyocd · CPU ~25 % · lost 0".
7. Run the checks once so you can say they pass today (optional, about 2 minutes):
   ```
   node showcase\engine\verify.mjs
   python stm32\multi\verify_multi.py
   ```
   Both end with "all checks passed".
8. Put the browser in full screen (F11) and close other windows.

**If you have no board with you:** run the showcase alone with `showcase\run_showcase.bat`, and skip
section 3. Everything in sections 1 and 2 works without the board.

---

## 1. Opening: what the project does (1 minute, no clicking)

Stay on the browser showcase tab, CS1 selected.

**Say:**
> "A PID controller has three gains. Normally an engineer picks them once and they stay fixed. In this
> project a reinforcement-learning agent, a small neural network, watches the process and re-picks the
> three gains every two samples, while the process runs. I trained it on four unstable processes. The
> first three come from the 2022 paper I started from; the fourth, the inverted pendulum, is my own
> addition. Everything you see on this page is the real trained agent, running in the browser."

---

## 2. The browser showcase (6 to 7 minutes)

### 2.1 CS1, magnetic levitation: the basic idea

1. Click **CS1 Magnetic levitation** (or press **1**), then **Reset** (or **R**).

   **They see:** the ball rises to the setpoint. The cyan line is the RL agent; the orange dashed line
   is the best fixed PID running side by side. The scoreboard shows **RL 15.1 %** overshoot against
   **19.9 %** for the fixed PID.

   **Say:**
   > "Reset replays the standard step test from rest. The scoreboard matches the Python step test
   > exactly: 15.1 % overshoot and 0.9 s settling for the agent, against 19.9 % and 2.5 s for the best
   > fixed PID. The authors' agent overshot by 57.8 % on this process."

2. Point at the **PID gains** plot.

   **Say:**
   > "These are the gains the agent picks. It starts aggressive to push the output up, then lowers the
   > gains as the output arrives. That is the whole point: gains that change with the situation."

3. Click **Kick +** (or **D**).

   **Say:**
   > "A kick is a sudden disturbance. Both controllers get exactly the same kick, at the same moment,
   > so any difference you see comes from the controller."

4. Under **Tweak the process**, click the preset **Gain K = 1.2** (a magnet 20 % stronger).

   **They see:** RL **27.2 %** overshoot, settles in **0.7 s**; fixed PID **43.9 %**, **2.3 s**.

   **Say:**
   > "The fixed PID was tuned for the nominal magnet. With a 20 % stronger one it overshoots by 44 %
   > and needs 2.3 seconds; the agent sees the faster response, backs off its gains, and settles three
   > times sooner."

### 2.2 The race is fair

**Say (while it settles):**
> "The orange PID is the best fixed PID I found by grid search, with the same structure and the same
> process. The agent's gain range is centred on it, so this comparison measures only one thing: what we
> gain by re-tuning live. Both get identical setpoints, disturbances and even identical noise samples."

### 2.3 CS3, the authors' hardest process

1. Click **CS3 Runaway reactor** (or **3**), then **Reset**.

   **Say:**
   > "This is the paper's hardest case: a slow unstable process, with time in minutes. The authors'
   > agent overshot by 99.7 % and took 58 minutes to settle. Mine gives 25.1 % and 7 minutes. The best
   > fixed PID gives 56.7 %."

2. Under **Tweak the process**, click the preset **Gain +20 %**.

   **They see:** RL **46.5 %**, settles in **6 min**; fixed PID **88.0 %**, **16 min**.

   **Say:**
   > "Each preset changes the process by about 20 % and replays the same step from rest. The agent was
   > trained only on the nominal process, so this shows how it copes with a process that differs from
   > its model: here it overshoots half as much and settles in 6 minutes instead of 16."

   (**Pole +20 %** works too: 30.8 % / 5 min against 62.1 % / 8 min.)

### 2.4 CS2: dead time (short)

1. Click **CS2 Levitation with delay** (or **2**), then **Reset**.

   **Say:**
   > "Same process, but every command arrives 0.4 s late. The pulses on the cable are commands still in
   > transit. This one is hard for any PID: the agent still overshoots 83 %, but the best fixed PID
   > overshoots 123 %."

2. Click the preset **Gain K = 1.2, dead time 0.3 s**.

   **They see:** the agent settles in **10.2 s** (81 % overshoot); the fixed PID (108 %) never settles:
   it keeps oscillating around the setpoint, and its IAE keeps growing.

   **Say:**
   > "With a stronger actuator the fixed PID's gains are too high for this delay, so it ends up in a
   > steady oscillation. The agent turns its gains down and settles."

### 2.5 The inverted pendulum: adapting to change

1. Click **Inverted pendulum** (or **4**), then **Reset**.

   **Say (be honest here):**
   > "At nominal settings the agent and the best fixed PID are practically equal: 16.2 % against
   > 15.9 % overshoot. This agent was trained on pendulums with random masses and lengths, so its
   > strength is adapting when the plant changes."

2. Click the preset **Cart mass +50 %**.

   **Say:**
   > "With a cart 50 % heavier, the agent gets 16.7 % overshoot and the fixed PID 35.2 %. Across a
   > whole grid of masses and lengths it wins about half the cells, so it is not better everywhere.
   > Its gain is adaptation, not beating every fixed design."

3. Click the preset **Heavy cart + long pole** (cart 1.8 kg, pole half-length 0.7 m). One click also
   puts noise, load and friction back to 0 and replays the 0 → 5° step.

   **They see:** the agent wins on every score: **23.9 %** overshoot against **56.1 %**, settling
   **0.7 s** against **0.9 s**, ISE **2.74** against **3.93**, IAE **0.88** against **1.37**.

   **Say:**
   > "This is the corner of the test grid furthest from the nominal pendulum. The fixed PID was tuned
   > for the nominal one and overshoots by more than half; the agent sees the slower response and
   > re-tunes, so it overshoots less than half as much and settles sooner."

### 2.6 How it matches Python (30 seconds)

**Say:**
> "The browser maths is checked against the Python simulation sample by sample, for all four processes
> (`showcase/engine/verify.mjs`). The largest difference is about one in a million."

---

## 3. The live board (4 to 5 minutes)

Switch to the **live board** tab (http://localhost:8000/?board). It has the same layout as the showcase
you just saw, so there is nothing new to explain: only the source of the numbers changed. Show the
board on the table.

### 3.1 What is running where

**Say:**
> "Now the same four agents run on this STM32F407 microcontroller. All four networks are in its flash
> at once, about 75 KB, and each process is simulated on the chip at its real sample time. So the
> whole control loop, from sensing to deciding to acting, runs on the microcontroller. The PC only
> watches: it reads the chip's memory through the same debug cable used for programming, without
> stopping the program."

Point at the green badge at the top right: **"STM32 · pyocd · CPU ~25 % · lost 0"**.

### 3.2 The chip's own step test

Point at the last line of the **Scoreboard**: **"Step test run on the chip at start-up"**.

**Say:**
> "When the board starts, it runs the step test of every agent itself. These are the chip's numbers,
> and next to them Python's: they are identical for all four processes. One network decision takes
> about 0.56 to 0.58 milliseconds at 168 MHz, so the chip spends about a quarter of its time computing
> and is idle the rest."

### 3.3 Switching agents live

1. Click the four process cards at the top (or press **1** to **4**), one after another.

   **They see:** the page switches instantly. Press the **blue USER button** on the board to show
   that it switches there too.

   **Say:**
   > "Switching only changes which process the chip steps. Nothing is reloaded, so it is instant, and
   > each process continues where it was."

2. On **CS1**, click **↻** (or press **R**).

   **They see:** the scoreboard shows **RL 15.1 %, fixed 19.9 %**, the same as the chip's start-up
   step test on the line below.

### 3.4 Disturbances and controller swap on the chip

1. Click **Kick +**. Both lines jump and recover.
2. Scroll the controls down to **Controller in charge** and click **Best fixed PID**: the main
   controller and the twin swap (the plots stay in view while you scroll).
3. Click **RL agent** to swap back.
4. On the pendulum, click the preset **Heavy cart + long pole**: the chip clears noise, load and
   friction, puts the RL agent in charge, and replays the 0 → 5° step on the changed pendulum. The
   scoreboard shows **RL 23.9 % / 0.7 s / ISE 2.74 / IAE 0.88** against **fixed 56.1 % / 0.9 s /
   3.93 / 1.37**: the same numbers as in the browser, checked on the board on 4 Dec 2026. (**Cart
   mass +50 %** gives 16.7 % against 35.2 %.) Click **reset** next to "Tweak the process" afterwards.

   Every process has one such preset. Checked on the board on 4 Dec 2026, identical in the browser:

   | Process | Preset | RL agent: overshoot, settling, IAE | Best fixed PID |
   |---|---|---|---|
   | CS1 | Gain K = 1.2 | 27.2 %, 0.7 s, 0.16 | 43.9 %, 2.3 s, 0.29 |
   | CS2 | Gain K = 1.2, dead time 0.3 s | 81.0 %, 10.2 s, 1.80 | 108.3 %, never settles (keeps oscillating) |
   | CS3 | Gain +20 % | 46.5 %, 6 min, 2.00 | 88.0 %, 16 min, 3.83 |
   | Pendulum | Heavy cart + long pole | 23.9 %, 0.72 s, 0.88 | 56.1 %, 0.90 s, 1.37 |

   Each preset first puts the other parameters, noise and load back to normal and the RL agent in
   charge, then replays the step from rest, so one click is enough.
5. If they ask for the equations, press **P** (or the **Physics** button): the formulas, constants and
   live state of the process. **How it works** shows the loop; the full derivations open from there.

**Say:**
> "Every button sends a command into a small mailbox in the chip's memory. The chip picks it up between
> two samples. The browser and the chip run the same code, so I verified the C code against the browser
> engine sample by sample, in random sessions with all these buttons."

### 3.5 The LEDs (if they ask)

| LED | Meaning |
|---|---|
| Green | blinks with every sample of the active process |
| Orange | start-up step tests; afterwards a short flash per command from the PC |
| Red | the active process ran away (click **↻** or press **R**) |
| Blue | the output is inside its 2 % band |

---

## 4. Closing (30 seconds)

**Say:**
> "So: one trained agent per process, a PID whose gains are re-chosen live, compared fairly against
> the best fixed PID, checked against Python sample by sample, and running in real time on a 168 MHz
> microcontroller with about 75 % of its time to spare."

Have these limitations ready, and say them before you are asked (details in `HOW_IT_WORKS.md` section 10):
- The agent expects setpoint changes at one point of its 0.2 s decision cycle, so the simulation waits
  up to one sample to apply a new setpoint. A future version should be trained with random timing.
- The pendulum agent is not better at nominal settings; its advantage is when the plant changes.
- CS2 still overshoots 83 %. Dead time on an unstable process is hard for any PID.
- The CS1 to CS3 pictures are illustrations; the numbers are exact.
- On the board the processes are simulated on the chip, not a physical plant.

---

## 5. If something goes wrong

| Problem | What to do |
|---|---|
| Bridge says it cannot find the board | Unplug and replug the USB cable, close STM32CubeIDE, run the bridge again. Still failing: `python stm32\multi\bridge\bridge.py --link openocd` (or `--link cubeprog`, slower). |
| Bridge says it cannot find `hw_shared`, or the sizes differ | The board has old firmware. Run `stm32\multi\build.bat` then `stm32\multi\flash.bat`, then the bridge again. |
| `ModuleNotFoundError: pyocd` or `websockets` | The venv is not active. Run the activate line from step 0.3, or `pip install websockets pyocd`. |
| "Address already in use" on port 8000 | Another server is running (often `run_showcase.bat`). Close that window, or start the bridge with `--http-port 8001` and use http://localhost:8001/. |
| Badge says "no board" or "bridge closed" | Look at the bridge window. Restart the bridge and reload the page (F5). |
| Pendulum "Ran away" with a lean setpoint and cart friction | Physics, not a bug: holding a lean makes the cart accelerate for ever, and friction then needs more than the 10 N limit (the page shows the force needed). Set the lean to 0° or the friction to 0, then **↻**. The red box under the picture explains it on screen. |
| Red LED on, the plot stopped | The process ran away (possible after big disturbances or extreme parameters). Click **reset** next to "Tweak the process", then **↻**. |
| Board misbehaves, nothing else helps | Press the black RESET button on the board, wait 2 seconds for the start-up step tests (orange LED), then restart the bridge. |
| No board at all, or it will not connect | Carry on with the browser showcase; it is the same agents and the same maths. If you want the live page anyway: `python stm32\multi\bridge\bridge.py --link host` runs the chip's C code on the laptop (needs gcc). |
| Browser showcase shows a blank page | Open it through the server (http://localhost:8000/), not by double-clicking the HTML file. |
| No internet in the room | Everything runs locally. Only the fonts come from the internet, and the page falls back to system fonts. |

---

## 6. Two-line cheat sheet

```
python stm32\multi\bridge\bridge.py        # then open http://localhost:8000/ and http://localhost:8000/live/
Keys (both pages): 1-4 process · R restart · D kick · P physics · H how it works · Space pause · T auto tour (showcase only)
```

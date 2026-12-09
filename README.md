# Body-Tracking Turret

A pan/tilt turret that finds a person with computer vision, follows their chest, and lights a
"fire" indicator when it's locked on. A **hardware AND-gate interlock** means the indicator can only turn on
when the software says it's locked **and** a physical ARM switch is on.

![Turret render](turret_render.png)

## Features

- **Real-time body tracking** with MediaPipe Pose (33 body landmarks per frame, on a laptop CPU)
- **Closed-loop proportional control** of two SG90 servos (pan + tilt), tuned in simulation
- **Hardware safety interlock:** 74LS08 AND gate + 2N2222 NPN driver. Software alone can't fire.
- **Face-exclusion zone:** no lock while any face landmark is near the aim point
- **Communication watchdog:** the Arduino shuts everything off if commands stop for 500 ms
- **Simulation mode:** test and tune the tracking with any fixed webcam before the hardware exists
- **Custom 3D-printed enclosure** (base with hidden Arduino, pan bracket, tilt head), modeled in Blender with Python

## How it works

```
 Webcam ──> Python (laptop) ──────────────USB serial──────────> Arduino Uno
             │ MediaPipe Pose: find body       "pan,tilt,state\n"     │
             │ chest = avg(shoulders, hips)     ~20x per second       ├─ D9  ──> pan servo
             │ P-controller: error -> angles                          ├─ D10 ──> tilt servo
             │ lock + face-clear check                                ├─ D4/D5 ─> status LEDs
             └ state: 0 search / 1 track / 2 locked                   └─ D7 ──┐
                                                                               ▼
                                         ARM switch ──> 74LS08 AND ──> 2N2222 ──> head LED
```

1. **Detect.** Each webcam frame goes through MediaPipe Pose. The target is the average of the
   shoulder and hip landmarks (11, 12, 23, 24), which is roughly the middle of the chest.
2. **Aim.** A proportional controller turns the pixel error between the aim point and the target into a
   change in servo angle: `pan += -KP * error_x`, `tilt += KP * error_y`. A 20 px deadzone stops jitter.
3. **Lock.** The target must stay within 40 px of the aim point for 3 frames in a row, and every face
   landmark must be outside the exclusion circle. Then the state is LOCKED.
4. **Actuate.** The Arduino rate-limits the servos (2° per 10 ms) and drives D7 HIGH only when LOCKED.
   The AND gate passes that to the transistor only if the ARM switch is also on.
5. **Fail safe.** No command for 500 ms means the Arduino returns to SEARCHING and the indicator turns off.

## Hardware

| Part | Qty | Notes |
|---|---|---|
| Arduino Uno | 1 | USB to the laptop for power + serial |
| SG90 micro servo | 2 | Pan and tilt |
| USB webcam | 1 | Any UVC webcam; a laptop camera works in `--sim` mode |
| 5 V 3 A power supply + barrel-jack screw terminal | 1 | Servo power, separate from the Arduino |
| 1000 µF capacitor | 1 | Across the servo supply |
| 74LS08 quad AND gate | 1 | Safety interlock |
| 2N2222 NPN transistor | 1 | Low-side switch for the indicator |
| Red LED + 390 Ω | 1 | "Fire" indicator in the head |
| Yellow / green LEDs + 390 Ω | 2 | Searching / locked status |
| DIP switch + 1 kΩ pull-down | 1 | ARM switch |
| 4.7 kΩ resistor, 10 nF capacitor | 1 each | Transistor base, chip decoupling |
| M3 × 16–20 mm screw, 4× M2.5 × 6 mm screws | | Tilt pivot, Arduino mount |

Full wiring with diagrams: **[WIRING.md](WIRING.md)**

**Power design:** the servos run from their own 5 V supply with a shared ground. Two SG90s can briefly
pull over 1 A, which would brown out the Arduino if powered from USB.

## 3D-printed parts

| File | Size (mm) | Purpose |
|---|---|---|
| `turret_base.stl` | 80 × 70 × 40 | Holds the pan servo; Arduino hidden inside; port window for USB and power |
| `base_cover.stl` | 80 × 70 × 7 | Snap-on bottom with Arduino Uno standoffs |
| `pan_bracket.stl` | 52 × 26 × 44 | U-bracket that pans; holds the tilt servo |
| `tilt_head.stl` | 37 × 28 × 50 | Tilting head for the camera and indicator |

PLA, 0.2 mm layers, 3 walls, 20% infill, **no supports**. About 80 g in total. The parts are generated
by the Python scripts in [`cad/`](cad/), run with Blender in the background. Print settings and assembly
steps are in **[PRINT_NOTES.md](PRINT_NOTES.md)**.

![Base and cover](base_cover_preview.png)

## Software setup

Requires Python 3.12 and the Arduino IDE.

```bash
pip install -r requirements.txt
```

1. Open `turret.ino` in the Arduino IDE and upload it to the Uno.
2. Note the port (Arduino IDE > Tools > Port), for example `COM3` or `/dev/ttyACM0`.

## Usage

```bash
python tracker.py --sim              # no hardware: crosshair moves like the turret would
python tracker.py --no-serial        # detection only, fixed crosshair
python tracker.py --port COM3        # drive the real turret
python test_turret.py --port COM3 --sweep     # hardware bench test, no camera
python test_turret.py --port COM3 --state 2   # force LOCKED to test the interlock
```

Press **q** in the video window to quit. On exit the tracker sends state 0 (indicator off).

## Tuning

All settings are at the top of `tracker.py`:

| Setting | Default | What it does |
|---|---|---|
| `KP` | 0.05 | Controller gain. Higher is faster, but it overshoots and oscillates past about 0.07. |
| `DEADZONE_PX` | 20 | Ignore errors smaller than this (stops servo buzz) |
| `LOCK_PX` / `LOCK_FRAMES` | 40 / 3 | How close and for how long before LOCKED |
| `FACE_CLEAR_FRAC` | 0.07 | Face-exclusion radius as a fraction of frame width |
| `INVERT_PAN` / `INVERT_TILT` | False | Flip if the turret turns away from the target |

`KP` was chosen by simulating the control loop with a step target. The settings were compared by
time-to-lock and overshoot:

| KP | Lock frames | Time to lock | Overshoot |
|---|---|---|---|
| 0.03 | 5 | 367 ms | 0 px |
| **0.05** | **3** | **200 ms** | **0 px** |
| 0.07 | 3 | 267 ms | 44 px |
| 0.09 | 3 | 333 ms | 105 px |

## Interlock test

Checked with `test_turret.py` and a multimeter on 74LS08 pin 3:

| ARM switch | Software state | Gate output | Indicator |
|---|---|---|---|
| OFF | 0 (searching) | _ V | off |
| OFF | 2 (locked) | _ V | **off** |
| ON | 0 (searching) | _ V | off |
| ON | 2 (locked) | _ V | **on** |

<!-- Fill in your measured voltages. -->

## Results

<!-- Replace with your own measurements once the hardware is built. -->
- Tracking rate: _ FPS on _ (laptop CPU)
- Time to lock (real hardware): _ ms
- Lock accuracy: _ px / _ °
- Demo video: _link_

## Project structure

```
tracker.py          Vision + control loop (MediaPipe, OpenCV, pyserial)
turret.ino          Arduino firmware: serial parser, servo rate limit, watchdog, LEDs
test_turret.py      Hardware bench test without a camera
WIRING.md           Circuit and breadboard layout
PLAN.md             Step-by-step build and test plan
PRINT_NOTES.md      3D print settings and assembly
cad/                Blender Python scripts that generate the printed parts
*.stl, *.3mf        Ready-to-print parts and sliced plate
*.blend             Blender models
```

## Future work

- Add a VL53L0X time-of-flight sensor so it only fires within a set distance range
- Move the breadboard circuit to a custom PCB (KiCad)
- Swap the P-controller for a PID controller, or add target-motion prediction

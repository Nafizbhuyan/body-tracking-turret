# Laser turret: step-by-step plan

Test each step before moving to the next. If something breaks, you'll know it was the last thing you added.

## Step 0: Order parts (1–3 weeks shipping)
- [ ] 2× SG90 servos (with horns and screws)
- [ ] *(optional)* Mini USB camera module. Your laptop webcam works for testing.
- [ ] 5V 3A+ power supply + DC barrel jack to screw terminal adapter
- [ ] 1000 µF capacitor (10 V or higher)
- [ ] 2N2222 (or 2N3904) transistors
- [ ] M3 screw (16–20 mm) and 4× M2.5 screws (~6 mm)
- [ ] *(later)* VL53L0X distance sensor

Already have: Arduino Uno, breadboard, jumpers, LEDs, resistors, 74LS08, DIP switch (2400 kit).
The "fire" indicator is a **red LED** in the head (no laser needed).

## Step 1: Software only, no parts needed (do this while waiting for shipping)
- [ ] Install Python 3.12 and the Arduino IDE
- [ ] `pip install -r requirements.txt`
- [ ] `python tracker.py --no-serial` with your laptop webcam
- [ ] Walk around and check that the red circle follows your chest, and that the status says
      LOCKED only when your chest is on the crosshair and your face is outside the blue circle

## Step 2: One servo
- [ ] Upload `turret.ino`
- [ ] Wire just the pan servo + external supply (see WIRING.md, tie the grounds together!)
- [ ] Open Arduino Serial Monitor at 115200, type `45,90,0` then `135,90,0` and watch it move
- [ ] Close Serial Monitor (only one program can use the port at a time)

## Step 3: Pan/tilt + camera tracking
- [ ] Assemble the pan/tilt kit, wire the tilt servo, add the 1000 µF capacitor
- [ ] Mount the camera on the head
- [ ] `python tracker.py --port COM3` (use your port)
- [ ] If it turns away from you, set `INVERT_PAN` / `INVERT_TILT` to True
- [ ] If it wobbles, lower `KP`. If it's sluggish, raise it.

## Step 4: Status LEDs
- [ ] Wire yellow (D4) and green (D5) LEDs with 390 Ω resistors
- [ ] Check: yellow = nobody there, green = locked
- [ ] Unplug USB while locked → LEDs should drop to "searching" within 0.5 s (auto-off works)

## Step 5: Head LED + interlock
- [ ] Wire the 74LS08, ARM switch, 2N2222, and the red head LED + 390 Ω resistor (WIRING.md)
- [ ] Verify all 4 cases: (ARM off, not locked) off · (ARM off, locked) **off** · (ARM on, not locked) off · (ARM on, locked) on
- [ ] Measure the 74LS08 output with a multimeter in each case and write it down (good for the README)

## Step 6: Mount the head LED
- [ ] Run the LED wires up to the head with slack for panning and tilting
- [ ] Put the LED in the hole on top of the head (tape or hot glue), pointing forward
- [ ] Leave `BEAM_OFFSET` at (0, 0): the aim point is the center of the camera image
- [ ] *(optional, later)* Swap the LED for a **1 mW** laser and calibrate `BEAM_OFFSET` against a wall

## Step 7: Distance sensor (upgrade)
- [ ] Add VL53L0X on I²C (A4 = SDA, A5 = SCL)
- [ ] Only "fire" (light the head LED) between e.g. 0.5 m and 3 m

## Step 8: Make it resume-ready
- [ ] GitHub repo: code, WIRING.md, a schematic drawn in KiCad, photos
- [ ] 30-second demo video
- [ ] Measure and write down numbers: tracking FPS, end-to-end latency, lock accuracy in pixels/degrees
- [ ] *(stretch)* Move the breadboard circuit onto a custom PCB (KiCad → JLCPCB)

Example resume bullet:
> Built a computer-vision tracking turret (Python/MediaPipe + Arduino) with a hardware AND-gate
> interlock and NPN driver for the target indicator, face-exclusion zone, and 500 ms communication
> watchdog; tracked targets at 30 FPS with <40 px lock error.

# Laser turret: 3D print notes

All STLs are in millimeters, already oriented for printing, and need **no supports**.

## Parts to print

| File | Size (mm) | What it is |
|---|---|---|
| `turret_base.stl` | 80 × 70 × 40 | Base box. Holds the **pan** SG90 servo and hides the Arduino. Solid top, open bottom, port window on the right side. Prints upside down (top face on the bed). |
| `base_cover.stl` | 80 × 70 × 7 | Snap-on bottom cover with 4 posts for the Arduino Uno. Prints flat, posts up. |
| `pan_bracket.stl` | 52 × 26 × 44 | U-bracket that turns left/right. The **tilt** SG90 servo goes through its left arm. |
| `tilt_head.stl` | 37 × 28 × 50 | Head that tilts up/down. Camera goes inside (lens through the front hole), laser goes in the top. Prints lying on its front face. |
| `laser_clip.stl` | 30 × 12 × 12 | *Optional.* Only needed if you use the kit's bracket instead of the printed head. |

You don't need the nylon bracket from the SG90 kit with these. Just use its 2 servos, horns and screws.

## Settings
- **Material:** PLA (any color)
- **Layer height:** 0.2 mm
- **Walls:** 3 perimeters
- **Infill:** 20%
- **Supports:** none
- **Brim:** optional, helps if the base corners lift

About 80 g of filament for all parts. Roughly 5–6 h total on a typical printer.

## Extra hardware
- **1× M3 screw, 16–20 mm long.** This is the tilt pivot on the right side. A 3 mm bolt from a hardware store works. In a pinch, a 3 mm nail or a piece of 2.85/3 mm filament also works.
- The servo screws and **double-arm horns** that come with the SG90s.
- **4× small screws for the Arduino** (M2.5 or #4, about 6 mm long). They self-tap into the 2.6 mm holes in the cover posts.

## Base and cover dimensions (mm)

| | |
|---|---|
| Base outside | 80 wide × 70 deep × 40 tall |
| Walls and top | 2.5 thick |
| Inside space | 75 × 65, 37.5 tall (the servo hangs down to 21.6 above the bottom) |
| Port window (right wall) | 46 wide × 24 tall, open at the bottom. USB, power jack and wires come out here. |
| Cover | 80 × 70 plate, 2 thick, plus a 5 mm tall rim that slides inside the base |
| Snap | 0.5 mm bumps on the rim click into a 0.6 mm groove inside the walls |
| Arduino posts | 4 posts, 6 wide × 4 tall, at the Uno R3 hole spacing |
| Room above the Arduino | Tallest Uno part (the USB jack) reaches 16.6. The servo bottom is at 21.6, so there is 5 mm to spare. |

To open the cover, push a flat screwdriver into the notch on the left edge and pry.

## Fit checks
- Servo slots are **23.3 × 12.8 mm** for an SG90 (22.8 × 12.2 body). The servo should drop in and rest on its tabs.
- Servo screw pilot holes are **2.0 mm**, **27.8 mm** apart.
- Horn recesses fit the SG90 **double-arm (straight) horn**: 35 × 7 mm, 1.6 mm deep, with a hole in the middle for the hub.
- Laser bore is **6.4 mm** for a 6 mm laser. The split on top lets it flex and grip.
- The pivot hole in the bracket is 3.4 mm (screw passes through). The hole in the head is 2.7 mm (screw bites into it).
- Cover too tight or too loose? Scale `base_cover.stl` in X/Y by 99.5% (looser) or 100.5% (tighter).
- If anything else is too tight, scale that part in X/Y by 101–102% or sand it a little.

## Assembly
1. **Base:** drop one SG90 into the base slot from the top and screw it in. Its cable hangs down inside the base.
2. **Arduino:** screw the Uno onto the cover posts with its USB jack facing the gap in the rim. Wire everything up, then snap the cover on. The USB and power jacks line up with the port window.
3. **Center both servos first.** Run the Arduino sketch with `90,90,0` (or the turret code), so both servos are at 90° before you attach anything.
4. **Pan bracket:** press a double-arm horn into the recess under the bracket floor, put the bracket on the pan servo shaft, and screw it down through the center hole.
5. **Tilt servo:** push the second SG90 into the bracket's left arm from the outside, shaft pointing inward, and screw it in.
6. **Head:** press the second double-arm horn into the recess on the head's left side. Fit the head between the arms with the horn on the tilt servo shaft and screw it on. Then put the M3 screw through the right arm into the head.
7. **Camera:** slide the camera board in from the open back so the lens sits in the front hole. Hot glue or tape it, and run the USB cable out the back.
8. **Laser:** push the laser into the hole on top, pointing forward. The split clamps it.

Note: the horn and servo heights in this design are based on typical SG90 measurements. If the head rubs an arm, add a washer on the pivot screw or sand the side boss on the head.

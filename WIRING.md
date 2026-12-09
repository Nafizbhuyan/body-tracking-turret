# Turret wiring

Two supplies, **one shared ground**:
- **Arduino 5V** (from USB) powers the 74LS08, the status LEDs and the ARM switch.
- **External 5V supply** powers the servos and the red "fire" LED in the head. Its GND connects to Arduino GND.

This version uses a **red LED in the head** instead of a laser. It lights up when the turret is locked on
and armed. The code doesn't change. A 1 mW laser can replace the LED later (see the end of this file).

## Breadboard layout

```
 TOP rails    = EXTERNAL 5V  (servos + head LED)
 BOTTOM rails = ARDUINO 5V   (74LS08, status LEDs, ARM switch)

 Connect the two - rails together (shared ground).
 NEVER connect the two + rails together.
```

## Servos (SG90)
| Wire | Goes to |
|---|---|
| Pan signal (orange) | D9 |
| Tilt signal (orange) | D10 |
| Red (+) on both | External 5V + (top rail) |
| Brown (−) on both | External 5V − **and** Arduino GND |

Put the **1000 µF capacitor** across the external 5V rail (long leg to +, striped side to −).

## Status LEDs (each LED has a 390 Ω resistor in series to GND)
| Pin | LED | Meaning |
|---|---|---|
| D4 | Yellow | Searching (no person) |
| D5 | Green | Locked on chest, face clear |

## Head LED + safety interlock (74LS08 + 2N2222)

```
                     Arduino 5V
                         |
                    [ARM switch]  (one switch from the DIP switch)
                         |
       D8 <--------------+-------------> 74LS08 pin 2 (1B)
                         |
                       [1kΩ]   pull-down: switch off = LOW
                         |
                        GND

  D7 ------------------------------------> 74LS08 pin 1 (1A)

  74LS08 pin 3 (1Y) --[4.7kΩ]--> 2N2222 BASE

                 External 5V (top + rail)
                     |
                  [390Ω]
                     |
              Red LED long leg (+)
              Red LED short leg (−)    <- this LED sits in the turret head
                     |
               2N2222 COLLECTOR
               2N2222 EMITTER ---> GND

  74LS08 pin 14 -> Arduino 5V    pin 7 -> GND
  10 nF capacitor between pin 14 and pin 7 (as close to the chip as you can)
```

How it works: the head LED only gets a path to ground through the transistor when the AND gate output
is HIGH. That needs **both** D7 (software says locked and face clear) **and** the physical ARM switch.
If the code has a bug that sets D7 HIGH, the switch still keeps it off.

LED current: (5 V − 2 V LED − 0.2 V transistor) / 390 Ω ≈ **7 mA**. That's bright and safe for a
standard red LED. For a brighter LED, use 220 Ω (≈ 13 mA). Don't go below 150 Ω.

**Wiring the LED into the head:** use two jumpers, or one longer pair of wires, from the breadboard up
to the head. Leave slack so the turret can pan and tilt. Push the LED into the laser hole on top
(6.4 mm fits a 5 mm LED with a bit of tape or hot glue) or glue it to the front.

2N2222 pins (flat side facing you, legs down): **E B C** left to right. Check your part's datasheet,
because some packages differ.

## Before first power-on
- [ ] Every ground is connected together
- [ ] Servo red wires go to the external supply, NOT the Arduino 5V pin
- [ ] Capacitor long leg on +
- [ ] Head LED long leg toward the resistor / +5V, short leg toward the transistor
- [ ] ARM switch is OFF

## Later: swapping in a laser
Replace the 390 Ω resistor + red LED with a **5V, 1 mW (Class 2)** laser module: red wire to the top
+ rail, blue/black wire to the 2N2222 collector. Avoid 5 mW modules for a turret that aims at people.

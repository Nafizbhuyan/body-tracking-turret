"""Bench test for the turret, no camera needed.

Sends "pan,tilt,state" to the Arduino 20x per second (so the 500 ms auto-off never trips).

  python test_turret.py --port COM3 --state 0          # yellow LED on, servos at 90
  python test_turret.py --port COM3 --state 2          # green LED on (+ head LED if ARM is on)
  python test_turret.py --port COM3 --sweep            # slowly sweep both servos
  python test_turret.py --port COM3 --pan 45 --tilt 120 --state 1

Ctrl+C stops it and sends state 0 (everything off).
"""
import argparse, math, time
import serial

ap = argparse.ArgumentParser()
ap.add_argument("--port", required=True, help="e.g. COM3 (Arduino IDE > Tools > Port)")
ap.add_argument("--pan", type=int, default=90)
ap.add_argument("--tilt", type=int, default=90)
ap.add_argument("--state", type=int, default=0, choices=[0, 1, 2], help="0 searching, 1 tracking, 2 locked")
ap.add_argument("--sweep", action="store_true", help="sweep pan 30-150 and tilt 60-120")
a = ap.parse_args()

ser = serial.Serial(a.port, 115200, timeout=0)
time.sleep(2)                         # Arduino resets when the port opens
print(f"Sending to {a.port}. Ctrl+C to stop.")
t0 = time.time()
try:
    while True:
        pan, tilt = a.pan, a.tilt
        if a.sweep:
            ph = (time.time() - t0) * 0.5
            pan = int(90 + 60 * math.sin(ph))
            tilt = int(90 + 30 * math.sin(ph * 0.7))
        ser.write(f"{pan},{tilt},{a.state}\n".encode())
        print(f"\r{pan:3d},{tilt:3d},{a.state}  ", end="", flush=True)
        time.sleep(0.05)
except KeyboardInterrupt:
    pass
finally:
    ser.write(b"90,90,0\n")
    ser.close()
    print("\nStopped, sent 90,90,0.")

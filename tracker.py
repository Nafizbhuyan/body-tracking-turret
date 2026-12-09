"""Body-tracking laser turret: finds a person's chest with MediaPipe Pose and steers the turret.

Usage:
    python tracker.py --no-serial          # test tracking with no Arduino attached
    python tracker.py --sim                # fixed webcam: the crosshair moves like the turret's aim
    python tracker.py --port COM3          # drive the turret (Arduino IDE > Tools > Port)
Press q to quit.

Sends "pan,tilt,state\n" to the Arduino about every 50 ms:
    state 0 = no person, 1 = tracking, 2 = locked on chest AND every face point is clear of the beam
The Arduino only allows the laser in state 2, and only if the hardware ARM switch is on.
"""
import argparse
import math
import time

import cv2
import mediapipe as mp

# --- Tuning -----------------------------------------------------------------
KP = 0.05           # degrees of correction per pixel of error, per frame
DEADZONE_PX = 20     # ignore small errors so the turret doesn't jitter
INVERT_PAN = False   # flip if the turret turns AWAY from you
INVERT_TILT = False
PAN_RANGE = (0, 180)
TILT_RANGE = (30, 150)   # must match the Arduino sketch

# Where the laser dot lands in the camera image, as an offset from the center (pixels).
# Calibrate: aim at a wall with the laser on, then set this to where the dot appears.
BEAM_OFFSET = (0, 0)

LOCK_PX = 40             # chest must be this close to the beam point...
LOCK_FRAMES = 3         # ...for this many frames in a row before the laser is allowed
FACE_CLEAR_FRAC = 0.07 # every face point must be at least this fraction of frame width from the beam
HEARTBEAT_S = 0.05       # resend at least this often so the Arduino's 500 ms auto-off never trips

# --sim only: the camera stays still and the crosshair shows where the turret would point.
SIM_HFOV_DEG = 70        # typical webcam horizontal field of view; sets pixels per degree
SIM_SERVO_DEG_S = 200    # matches the Arduino's 2 deg / 10 ms rate limit
# ---------------------------------------------------------------------------

TORSO = (11, 12, 23, 24)     # shoulders + hips: aim at the chest
FACE = range(0, 11)          # nose, eyes, ears, mouth


def torso_center(lm, w, h):
    pts = [lm[i] for i in TORSO if lm[i].visibility > 0.5]
    if len(pts) < 2:
        return None
    return (int(sum(p.x for p in pts) / len(pts) * w),
            int(sum(p.y for p in pts) / len(pts) * h))


def face_clear(lm, w, h, beam):
    # Conservative: use every face point MediaPipe predicts, even low-visibility ones.
    min_d = FACE_CLEAR_FRAC * w
    for i in FACE:
        if math.hypot(lm[i].x * w - beam[0], lm[i].y * h - beam[1]) < min_d:
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", help="Arduino serial port, e.g. COM3")
    ap.add_argument("--cam", type=int, default=0, help="camera index")
    ap.add_argument("--no-serial", action="store_true", help="run without an Arduino")
    ap.add_argument("--sim", action="store_true",
                    help="simulate the turret with a fixed webcam (implies --no-serial)")
    args = ap.parse_args()
    if args.sim:
        args.no_serial = True

    ser = None
    if not args.no_serial:
        if not args.port:
            ap.error("--port is required unless --no-serial is set")
        import serial
        ser = serial.Serial(args.port, 115200, timeout=0)
        time.sleep(2)  # the Uno resets when the port opens

    cap = cv2.VideoCapture(args.cam)
    pose = mp.solutions.pose.Pose(model_complexity=0, min_detection_confidence=0.5)

    pan, tilt = 90.0, 90.0
    sim_pan, sim_tilt = 90.0, 90.0      # where the simulated servos actually are (rate limited)
    lock_count = 0
    last_send = 0.0
    last_t = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera read failed")
            break
        h, w = frame.shape[:2]
        now = time.time()
        dt, last_t = now - last_t, now

        if args.sim:
            # Servos chase the commanded angle at their max speed, like the real ones.
            step = SIM_SERVO_DEG_S * dt
            sim_pan += max(-step, min(step, pan - sim_pan))
            sim_tilt += max(-step, min(step, tilt - sim_tilt))
            ppd = w / SIM_HFOV_DEG                     # pixels per degree
            sx = 1 if INVERT_PAN else -1               # same sign convention as the control law below
            sy = -1 if INVERT_TILT else 1
            beam = (int(w // 2 + sx * (sim_pan - 90) * ppd + BEAM_OFFSET[0]),
                    int(h // 2 + sy * (sim_tilt - 90) * ppd + BEAM_OFFSET[1]))
            beam = (max(0, min(w - 1, beam[0])), max(0, min(h - 1, beam[1])))
        else:
            beam = (w // 2 + BEAM_OFFSET[0], h // 2 + BEAM_OFFSET[1])

        result = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        lm = result.pose_landmarks.landmark if result.pose_landmarks else None
        target = torso_center(lm, w, h) if lm else None

        state = 0
        if target:
            state = 1
            ex, ey = target[0] - beam[0], target[1] - beam[1]
            if abs(ex) > DEADZONE_PX:
                pan += (-1 if INVERT_PAN else 1) * -KP * ex
            if abs(ey) > DEADZONE_PX:
                tilt += (-1 if INVERT_TILT else 1) * KP * ey
            pan = max(PAN_RANGE[0], min(PAN_RANGE[1], pan))
            tilt = max(TILT_RANGE[0], min(TILT_RANGE[1], tilt))

            lock_count = lock_count + 1 if math.hypot(ex, ey) < LOCK_PX else 0
            clear = face_clear(lm, w, h, beam)
            if lock_count >= LOCK_FRAMES and clear:
                state = 2

            cv2.circle(frame, target, 10, (0, 0, 255), 2)
            cv2.line(frame, beam, target, (0, 255, 255), 1)
            for i in FACE:
                cv2.circle(frame, (int(lm[i].x * w), int(lm[i].y * h)), 3,
                           (0, 255, 0) if clear else (0, 0, 255), -1)
        else:
            lock_count = 0

        if ser and now - last_send >= HEARTBEAT_S:
            ser.write(f"{int(pan)},{int(tilt)},{state}\n".encode())
            last_send = now

        # Overlay: beam point, face-exclusion circle, status
        cv2.drawMarker(frame, beam, (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
        cv2.circle(frame, beam, int(FACE_CLEAR_FRAC * w), (255, 255, 0), 1)
        label = ["SEARCHING", "TRACKING", "LOCKED - FIRE OK"][state]
        cv2.putText(frame, f"{label}  pan {int(pan)} tilt {int(tilt)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0) if state == 2 else (0, 200, 255), 2)
        if args.sim:
            cv2.putText(frame, "SIMULATION - crosshair = turret aim", (10, h - 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.imshow("turret", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    if ser:
        ser.write(f"{int(pan)},{int(tilt)},0\n".encode())  # laser off on exit
        ser.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

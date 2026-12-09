// Turret firmware for Arduino Uno.
// Receives "pan,tilt,state\n" over USB serial from tracker.py.
//   state 0 = searching (no person), 1 = tracking, 2 = locked on chest AND face clear of the beam
//
// The laser turns on only if ALL of these are true:
//   - the laptop says state 2 (locked, face clear)
//   - a command arrived in the last 500 ms (auto-off if the laptop/USB dies)
//   - the ARM switch is on (checked here AND by the 74LS08 AND gate in hardware)
// See WIRING.md for the circuit.

#include <Servo.h>

// --- Pins -------------------------------------------------------------------
const int PAN_PIN   = 9;
const int TILT_PIN  = 10;
const int LASER_REQ = 7;   // -> 74LS08 input A (and red LED). NOT the laser directly.
const int ARM_IN    = 8;   // ARM switch (HIGH = armed), same switch feeds 74LS08 input B
const int LED_YEL   = 4;   // searching
const int LED_GRN   = 5;   // locked

// --- Limits -----------------------------------------------------------------
const int PAN_MIN = 0,   PAN_MAX = 180;
const int TILT_MIN = 30, TILT_MAX = 150;
const float MAX_STEP_DEG = 2.0;            // 2 deg per 10 ms tick = 200 deg/s
const unsigned long TICK_MS = 10;
const unsigned long TIMEOUT_MS = 500;      // no command for this long -> laser off, LEDs searching

Servo panServo, tiltServo;
float panPos = 90, tiltPos = 90;
int panTarget = 90, tiltTarget = 90;
int state = 0;

char buf[24];
byte len = 0;
unsigned long lastTick = 0, lastMsg = 0;

void setup() {
  // Laser request LOW before anything else.
  pinMode(LASER_REQ, OUTPUT);
  digitalWrite(LASER_REQ, LOW);
  pinMode(ARM_IN, INPUT);                  // external 1k pull-down, see WIRING.md
  pinMode(LED_YEL, OUTPUT);
  pinMode(LED_GRN, OUTPUT);

  Serial.begin(115200);
  panServo.attach(PAN_PIN);
  tiltServo.attach(TILT_PIN);
  panServo.write(90);
  tiltServo.write(90);
}

void readSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      buf[len] = '\0';
      int p, t, s;
      if (sscanf(buf, "%d,%d,%d", &p, &t, &s) == 3) {
        panTarget  = constrain(p, PAN_MIN, PAN_MAX);
        tiltTarget = constrain(t, TILT_MIN, TILT_MAX);
        state = (s >= 0 && s <= 2) ? s : 0;
        lastMsg = millis();
      }
      len = 0;
    } else if (c != '\r') {
      if (len < sizeof(buf) - 1) buf[len++] = c;
      else len = 0;                        // garbage line, drop it
    }
  }
}

void loop() {
  readSerial();

  bool fresh = (millis() - lastMsg) < TIMEOUT_MS;
  int s = fresh ? state : 0;
  bool armed = digitalRead(ARM_IN) == HIGH;

  digitalWrite(LASER_REQ, (s == 2 && armed) ? HIGH : LOW);
  digitalWrite(LED_YEL, s == 0 ? HIGH : LOW);
  digitalWrite(LED_GRN, s == 2 ? HIGH : LOW);

  if (millis() - lastTick >= TICK_MS) {
    lastTick = millis();
    panPos  += constrain(panTarget  - panPos,  -MAX_STEP_DEG, MAX_STEP_DEG);
    tiltPos += constrain(tiltTarget - tiltPos, -MAX_STEP_DEG, MAX_STEP_DEG);
    panServo.write(round(panPos));
    tiltServo.write(round(tiltPos));
  }
}

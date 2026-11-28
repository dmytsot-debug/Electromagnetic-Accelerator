// Optical gate simulation (breadboard, ESP32, no high voltage)
//
// Rehearses the stage-one firmware from the build guide, tab 5:
//   1. Button pressed: trigger pin HIGH (the green LED stands in for the IGBT gate).
//   2. Gate 1 beam breaks: trigger pin LOW. That is the cut-off.
//      If no break arrives before TIMEOUT_US the trigger drops anyway.
//   3. Gate 2 beam breaks: chronograph. Speed = gate spacing / time between breaks.
//
// Each gate is an IR LED facing a phototransistor with a 10 k pull-up:
//   beam clear   -> phototransistor conducts -> pin LOW
//   beam blocked -> pull-up wins             -> pin HIGH
//
// Libraries: Adafruit SSD1306, Adafruit GFX. Board: ESP32 Dev Module.

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// ---- Pins (labels as printed on the board) ------------------------------------
const int PIN_GATE1   = 27;  // D27  cut-off gate signal
const int PIN_GATE2   = 26;  // D26  chronograph gate signal
const int PIN_TRIGGER = 18;  // D18  trigger LED now, gate driver input on the gun
const int PIN_ARM     = 25;  // D25  button to GND, internal pull-up
// OLED on the default I2C pins: SDA = D21, SCL = D22.

// ---- Geometry: measure yours and edit -------------------------------------------
const float GATE_SPACING_MM = 99.06;  // 39 breadboard rows
const float SLUG_LENGTH_MM  = 30.0;   // the card strip

// ---- Behaviour ------------------------------------------------------------------
const uint32_t TIMEOUT_US        = 3000000;  // sim: 3 s for a hand. Gun: 12000 (12 ms)
const uint32_t CUT_DELAY_US      = 0;        // tuned on the gun in 100 us steps
const uint32_t CHRONO_TIMEOUT_US = 3000000;  // give up on gate 2 after this

Adafruit_SSD1306 oled(128, 64, &Wire, -1);

// Written in the interrupt handlers, read in loop().
volatile bool     live = false;
volatile bool     g1Seen, g1Gone, g2Seen, g2Gone;
volatile uint32_t g1Rise, g1Fall, g2Rise, g2Fall;

void IRAM_ATTR isrGate1() {
  uint32_t now = micros();
  if (!live) return;
  if (digitalRead(PIN_GATE1)) {
    if (!g1Seen) { g1Rise = now; g1Seen = true; }
  } else if (g1Seen) {
    g1Fall = now; g1Gone = true;
  }
}

void IRAM_ATTR isrGate2() {
  uint32_t now = micros();
  if (!live) return;
  if (digitalRead(PIN_GATE2)) {
    if (!g2Seen) { g2Rise = now; g2Seen = true; }
  } else if (g2Seen) {
    g2Fall = now; g2Gone = true;
  }
}

int shot = 0;

void showIdle() {
  bool b1 = digitalRead(PIN_GATE1), b2 = digitalRead(PIN_GATE2);
  oled.clearDisplay();
  oled.setCursor(0, 0);
  oled.println("OPTICAL GATE SIM");
  oled.println();
  oled.print("gate 1: "); oled.println(b1 ? "BLOCKED" : "clear");
  oled.print("gate 2: "); oled.println(b2 ? "BLOCKED" : "clear");
  oled.println();
  oled.println((b1 || b2) ? "clear both gates" : "press button to fire");
  oled.display();
}

void fireShot() {
  noInterrupts();
  g1Seen = g1Gone = g2Seen = g2Gone = false;
  live = true;
  interrupts();

  uint32_t t0 = micros();
  digitalWrite(PIN_TRIGGER, HIGH);

  // Tight loop on purpose: nothing else runs until the cut.
  while (!g1Seen && (micros() - t0) < TIMEOUT_US) { }
  bool timedOut = !g1Seen;
  if (!timedOut && CUT_DELAY_US > 0) delayMicroseconds(CUT_DELAY_US);
  digitalWrite(PIN_TRIGGER, LOW);
  uint32_t tCut = micros();

  // Chronograph: wait for gate 2 to break and clear again.
  while ((micros() - tCut) < CHRONO_TIMEOUT_US) {
    if (g2Gone && !digitalRead(PIN_GATE2) && (micros() - g2Fall) > 200000) break;
    delay(1);
  }
  live = false;
  shot++;

  float onMs  = (tCut - t0) / 1000.0;
  long  lagUs = timedOut ? -1 : (long)(tCut - g1Rise);          // beam break to trigger LOW
  float abMs  = (g1Seen && g2Seen && (int32_t)(g2Rise - g1Rise) > 0) ? (int32_t)(g2Rise - g1Rise) / 1000.0 : -1;  // gate 2 first = noise: no speed
  float v     = abMs > 0 ? GATE_SPACING_MM / abMs : -1;          // mm/ms = m/s
  // Second opinion on speed: card length / time each beam stayed blocked.
  float v1 = (g1Seen && g1Gone) ? SLUG_LENGTH_MM / ((g1Fall - g1Rise) / 1000.0) : -1;
  float v2 = (g2Seen && g2Gone) ? SLUG_LENGTH_MM / ((g2Fall - g2Rise) / 1000.0) : -1;

  Serial.printf("%d,%s,%.3f,%ld,%.3f,%.4f,%.4f,%.4f\n",
                shot, timedOut ? "TIMEOUT" : "CUT", onMs, lagUs, abMs, v, v1, v2);

  oled.clearDisplay();
  oled.setCursor(0, 0);
  oled.printf("Shot %d  %s\n", shot, timedOut ? "TIMEOUT" : "CUT");
  oled.printf("on   %.1f ms\n", onMs);
  if (timedOut) oled.println("lag  -");
  else          oled.printf("lag  %ld us\n", lagUs);
  if (v > 0) {
    oled.printf("1-2  %.1f ms\n", abMs);
    oled.printf("v    %.3f m/s\n", v);
  } else {
    oled.println("1-2  no gate 2");
    oled.println("v    -");
  }
  oled.printf("v1 %.2f v2 %.2f\n", v1, v2);
  oled.println("press for next shot");
  oled.display();

  while (digitalRead(PIN_ARM) == LOW) delay(10);   // wait for button release
  delay(200);
  while (digitalRead(PIN_ARM) == HIGH) delay(10);  // hold the result until the next press
  while (digitalRead(PIN_ARM) == LOW) delay(10);
  delay(200);
}

void setup() {
  pinMode(PIN_TRIGGER, OUTPUT);
  digitalWrite(PIN_TRIGGER, LOW);   // first thing: the "IGBT" is off
  pinMode(PIN_GATE1, INPUT);
  pinMode(PIN_GATE2, INPUT);
  pinMode(PIN_ARM, INPUT_PULLUP);
  Serial.begin(115200);

  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED not found at 0x3C; check SDA/SCL. Continuing on serial only.");
  }
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);

  attachInterrupt(digitalPinToInterrupt(PIN_GATE1), isrGate1, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_GATE2), isrGate2, CHANGE);
  Serial.println("shot,result,on_ms,lag_us,gate1_to_gate2_ms,v_mps,v_len_gate1_mps,v_len_gate2_mps");
}

void loop() {
  static uint32_t lastDraw = 0;
  if (millis() - lastDraw > 150) { showIdle(); lastDraw = millis(); }

  if (digitalRead(PIN_ARM) == LOW) {
    delay(20);                                             // debounce
    if (digitalRead(PIN_ARM) == LOW &&
        !digitalRead(PIN_GATE1) && !digitalRead(PIN_GATE2)) {
      fireShot();
    }
  }
}

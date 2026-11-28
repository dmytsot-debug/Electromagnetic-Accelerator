// coilgun_controller.ino
// ESP32 / ESP32-S3 / ESP32-C3 dev boards (Arduino-ESP32 core 2.x or 3.x)
// Pins below are for the classic ESP32 dev board; S3 and C3 maps are in the #if block.
// Single-stage coilgun bench: ARM/FIRE interlock, bank-voltage check,
// IGBT trigger with optical-gate cut-off, timeout backstop, and chronograph.
//
// Pin map (matches the bench schematic; change here if you rewire)
//   GPIO26  out  Gate driver J1 TRIG (HIGH = IGBT on). R3 (10k to GND) on the gate
//                driver PCB holds it off while the ESP32 resets/boots.
//   GPIO27  in   Optical gate 1 (cut-off), 10k pull-up to 3V3
//   GPIO25  in   Optical gate 2 (chronograph, GATE_SPACING_M past gate 1), 10k pull-up to 3V3
//   GPIO34  ADC  Bank divider 470k / 8.2k + 1 nF  (126 V -> 2.16 V)
//   GPIO32  in   ARM key switch to GND (internal pull-up)
//   GPIO33  in   FIRE button to GND (internal pull-up)
//   GPIO23  out  FIRE button light, through Q1 (2N2222, 1k base, 100k pull-down) in the firing box.
//                The light tells you what the ESP32 thinks, since the serial monitor
//                can't be open during a live test:
//                  off         = not armed (key off, or key was on at boot / after a TIMEOUT: cycle it)
//                  fast blink  = bank voltage out of range (below V_MIN_FIRE or above V_MAX_FIRE)
//                  slow blink  = a gate reads blocked, or the 2 s cooldown is running
//                  double blink = last shot TIMED OUT (gate 1 never saw the slug): check the slug
//                                 seating and gate 1, then turn the key OFF and ON
//                  solid       = ready: FIRE will shoot
//
// Power the ESP32 from the 5 V battery bank only. The divider ties ESP32 GND
// to bank -, so never have a laptop on USB while the bank is connected.

#include <Arduino.h>
#if !defined(ARDUINO_ARCH_ESP32)
#error "Wrong board: choose Tools > Board > esp32 > ESP32 Dev Module (install 'esp32 by Espressif Systems' in Boards Manager if the esp32 menu is missing)"
#endif
#include "soc/gpio_reg.h"
#include "esp_timer.h"

// ---------------- pins: picked automatically from the board selected in Tools > Board
// Gate pins stay below GPIO32 (fast register access); VBANK is always an ADC1 pin
// (ADC2 is unusable when Wi-Fi is on); no strapping pins on the gate-driver output.
#if CONFIG_IDF_TARGET_ESP32
// "ESP32 Dev Module" / ESP32-DevKitC / DOIT DevKit V1 / NodeMCU-32S
constexpr int PIN_GATE_OUT = 26;
constexpr int PIN_CUTOFF   = 27;
constexpr int PIN_CHRONO   = 25;
constexpr int PIN_VBANK    = 34;   // ADC1_CH6, input only
constexpr int PIN_ARM      = 32;
constexpr int PIN_FIRE     = 33;
constexpr int PIN_LED      = 23;   // FIRE button light via Q1 in the firing box (was 2, the on-board LED)
#elif CONFIG_IDF_TARGET_ESP32S3
// "ESP32S3 Dev Module" / ESP32-S3-DevKitC-1
constexpr int PIN_GATE_OUT = 5;
constexpr int PIN_CUTOFF   = 6;
constexpr int PIN_CHRONO   = 7;
constexpr int PIN_VBANK    = 1;    // ADC1_CH0
constexpr int PIN_ARM      = 15;
constexpr int PIN_FIRE     = 16;
constexpr int PIN_LED      = -1;   // on-board LED is an RGB pixel; status LED disabled
#elif CONFIG_IDF_TARGET_ESP32C3
// "ESP32C3 Dev Module" / ESP32-C3-DevKitM-1
constexpr int PIN_GATE_OUT = 10;
constexpr int PIN_CUTOFF   = 5;
constexpr int PIN_CHRONO   = 7;
constexpr int PIN_VBANK    = 4;    // ADC1_CH4 (C3 ADC tops out near 2.5 V; 2.16 V is fine)
constexpr int PIN_ARM      = 1;
constexpr int PIN_FIRE     = 3;
constexpr int PIN_LED      = -1;   // on-board LED is an RGB pixel; status LED disabled
#else
#error "Unsupported board: select an ESP32, ESP32-S3 or ESP32-C3 dev board"
#endif
static_assert(PIN_GATE_OUT < 32 && PIN_CUTOFF < 32 && PIN_CHRONO < 32, "fast-path pins must be < 32");

void setLed(bool on) { if (PIN_LED >= 0) digitalWrite(PIN_LED, on ? HIGH : LOW); }

// ---------------- settings
// Phototransistor pulls the pin LOW while it sees the IR LED, so a beam break reads HIGH.
// If your gates are wired the other way, set this to false.
constexpr bool  BEAM_BROKEN_HIGH = true;

constexpr float DIV_RATIO     = (470.0f + 8.2f) / 8.2f;  // 58.32
constexpr float VBANK_CAL     = 1.000f;   // calibrate: charge to ~100 V, send 's', VBANK_CAL = meter reading / printed bank V
constexpr float V_MIN_FIRE    = 35.0f;    // refuse to fire below this (sim cut-off at 35 V: 14.88 ms)
constexpr float V_MAX_FIRE    = 127.0f;   // 2 x 63 V caps in series: never above this

// Backstop if gate 1 never trips: TIMEOUT_FACTOR x the simulated cut-off time at the measured bank
// voltage (simulation/coilgun_model.py). Low-voltage shots are slow, so they get longer:
// 126 V -> 7.7 ms, 80 V -> 10.0 ms, 40 V -> 17.9 ms, 35 V -> 20.8 ms.
struct CutPoint { float v; float ms; };
constexpr CutPoint SIM_CUT[] = {{35, 14.88f}, {40, 12.75f}, {45, 11.28f}, {50, 10.21f}, {60, 8.73f},
                                {80, 7.11f}, {100, 6.24f}, {120, 5.66f}, {126, 5.52f}};
constexpr int      SIM_CUT_N      = sizeof(SIM_CUT) / sizeof(SIM_CUT[0]);
constexpr float    TIMEOUT_FACTOR = 1.4f;
constexpr uint32_t MAX_PULSE_CAP_US = 21000;   // never longer than this, whatever the table says
// Soft timeout (added after the 2026-11-27 IGBT failure). If gate 1 never trips, the slug is stuck
// or went backwards, and the coil is still carrying 100-200 A. Switching that off is what makes the
// big turn-off spike. So on a timeout the IGBTs stay ON and the bank drains through the coil; they
// switch off once the bank reads below V_DRAIN_OFF (coil current under ~30 A), or after DRAIN_MAX_US.
// Cost: the whole bank's energy heats the coil (about +15 C at 80 V, +35 C at 126 V). Fault case only.
constexpr float    V_DRAIN_OFF    = 8.0f;     // bank volts; 8 V / 0.30 ohm loop = ~27 A at switch-off
constexpr int      DRAIN_LOW_READS = 5;       // consecutive low readings before switching off
constexpr uint32_t DRAIN_MAX_US   = 120000;   // 8 time constants (RC = 0.05 F x 0.30 ohm = 15 ms)
constexpr uint32_t BLANK_US       = 300;     // ignore gate 1 right after turn-on (switching noise)
constexpr uint32_t CHRONO_WAIT_US = 500000;  // give up on gate 2 after 0.5 s
// MEASURE THIS on the real barrel: distance from gate 1's beam to gate 2's beam, in metres.
// 0.220 is the 3D model's value; the real gate 2 sits on the barrel, so it will be shorter.
constexpr float    GATE_SPACING_M = 0.220f;
// Speeds outside this window are reported as NA (a noise trip, not the slug). Sim: 18.7 m/s at 126 V.
constexpr float    V_PLAUSIBLE_MIN = 4.0f;
constexpr float    V_PLAUSIBLE_MAX = 40.0f;
// Ignore gate 2 until the slug could have got there at V_PLAUSIBLE_MAX. This also skips the
// turn-off spike right after the cut-off. Follows GATE_SPACING_M automatically (220 mm: 5.5 ms).
constexpr uint32_t CHRONO_BLANK_US = (uint32_t)(GATE_SPACING_M / V_PLAUSIBLE_MAX * 1e6f);
constexpr uint32_t COOLDOWN_MS    = 2000;    // minimum time between shots
constexpr uint32_t DEBOUNCE_MS    = 30;      // FIRE must read pressed for 30 ms
constexpr uint32_t ARM_OFF_MS     = 50;      // ARM must read OFF this long to count as "turned off"

constexpr uint32_t GATE_MASK = 1UL << PIN_GATE_OUT;

// ---------------- shot state shared with ISRs
volatile bool    shotActive = false;
volatile bool    cutDone    = false;
volatile bool    chronoDone = false;
volatile int64_t tOn = 0, tCut = 0, tChrono = 0;

static inline bool IRAM_ATTR beamBrokenFast(int pin) {
  bool high = REG_READ(GPIO_IN_REG) & (1UL << pin);   // gate pins are all < 32
  return BEAM_BROKEN_HIGH ? high : !high;
}

static inline void IRAM_ATTR gateOff() { REG_WRITE(GPIO_OUT_W1TC_REG, GATE_MASK); }
static inline void IRAM_ATTR gateOn()  { REG_WRITE(GPIO_OUT_W1TS_REG, GATE_MASK); }

void IRAM_ATTR isrCutoff() {
  if (!shotActive || cutDone) return;
  int64_t now = esp_timer_get_time();
  if (now - tOn < BLANK_US) return;
  if (!beamBrokenFast(PIN_CUTOFF)) return;   // reject glitches
  gateOff();
  tCut = now;
  cutDone = true;
}

void IRAM_ATTR isrChrono() {
  if (!shotActive || !cutDone || chronoDone) return;
  int64_t now = esp_timer_get_time();
  if (now - tCut < CHRONO_BLANK_US) return;  // too soon to be the slug: turn-off spike or noise
  if (!beamBrokenFast(PIN_CHRONO)) return;
  tChrono = now;
  chronoDone = true;
}

// ---------------- helpers
bool beamBroken(int pin) { return digitalRead(pin) == (BEAM_BROKEN_HIGH ? HIGH : LOW); }
bool armOn()   { return digitalRead(PIN_ARM)  == LOW; }
bool firePressedRaw() { return digitalRead(PIN_FIRE) == LOW; }

// Timeout for a shot from bank voltage v: TIMEOUT_FACTOR x the interpolated simulated cut-off time.
uint32_t maxPulseUs(float v) {
  float ms = SIM_CUT[0].ms;                               // at or below 35 V: the slowest entry
  if (v >= SIM_CUT[SIM_CUT_N - 1].v) {
    ms = SIM_CUT[SIM_CUT_N - 1].ms;
  } else {
    for (int i = 0; i < SIM_CUT_N - 1; i++) {
      if (v >= SIM_CUT[i].v && v < SIM_CUT[i + 1].v) {
        float f = (v - SIM_CUT[i].v) / (SIM_CUT[i + 1].v - SIM_CUT[i].v);
        ms = SIM_CUT[i].ms + f * (SIM_CUT[i + 1].ms - SIM_CUT[i].ms);
        break;
      }
    }
  }
  uint32_t us = (uint32_t)(ms * TIMEOUT_FACTOR * 1000.0f);
  return us < MAX_PULSE_CAP_US ? us : MAX_PULSE_CAP_US;
}

float readBankVolts() {
  uint32_t mv = 0;
  for (int i = 0; i < 16; i++) mv += analogReadMilliVolts(PIN_VBANK);
  return (mv / 16.0f) / 1000.0f * DIV_RATIO * VBANK_CAL;
}

// Returns nullptr when ready, otherwise the reason it isn't.
const char* notReadyReason(float v) {
  if (v < V_MIN_FIRE)          return "bank below V_MIN_FIRE";
  if (v > V_MAX_FIRE)          return "bank ABOVE V_MAX_FIRE - discharge it";
  if (beamBroken(PIN_CUTOFF))  return "gate 1 blocked (slug in gate or IR LED off)";
  if (beamBroken(PIN_CHRONO))  return "gate 2 blocked";
  return nullptr;
}

// ---------------- arming / button state
bool     armSeenOff     = false;   // ARM must go OFF -> ON after boot and after a TIMEOUT shot
bool     armOffTiming   = false;   // ARM is reading OFF; counting toward ARM_OFF_MS
uint32_t armOffSinceMs  = 0;
bool     fireLatched    = true;    // FIRE must be released before it counts again
bool     fireStable     = false;
bool     fireLastRaw    = false;
uint32_t fireChangedMs  = 0;
uint32_t lastShotMs     = 0;
uint32_t shotCount      = 0;

// Soft-timeout drain: keep the IGBTs on until the bank (and so the coil current) is low.
// Returns false if the ARM key was turned off during the drain (that still cuts at once).
bool drainBank() {
  int64_t t0 = esp_timer_get_time();
  int lowReads = 0;
  while (esp_timer_get_time() - t0 < (int64_t)DRAIN_MAX_US) {
    if (!armOn()) { gateOff(); return false; }
    float v = analogReadMilliVolts(PIN_VBANK) / 1000.0f * DIV_RATIO * VBANK_CAL;
    lowReads = (v < V_DRAIN_OFF) ? lowReads + 1 : 0;
    if (lowReads >= DRAIN_LOW_READS) break;
  }
  gateOff();
  return true;
}

// ---------------- the shot
bool timeoutLock = false;   // set by a TIMEOUT shot; cleared when the ARM key is turned OFF

void fireShot(float vBefore) {
  bool timedOut = false, armDropped = false, drainCapped = false;
  const uint32_t maxUs = maxPulseUs(vBefore);

  cutDone = false; chronoDone = false; tCut = 0; tChrono = 0;

  noInterrupts();
  tOn = esp_timer_get_time();
  shotActive = true;
  gateOn();
  interrupts();

  // Gate-1 ISR is the primary cut-off. This loop is the backstop: it also watches gate 1's
  // level, so a missed edge (or one that arrived during BLANK_US) still cuts at the beam break.
  bool cutByPoll = false;
  int brokenReads = 0;
  while (!cutDone) {
    int64_t now = esp_timer_get_time(), dt = now - tOn;
    brokenReads = (dt >= BLANK_US && beamBrokenFast(PIN_CUTOFF)) ? brokenReads + 1 : 0;
    if (brokenReads >= 3) {                    // 3 reads in a row: not a single noise spike
      gateOff();
      noInterrupts();
      if (!cutDone) { tCut = now; cutDone = true; cutByPoll = true; }
      interrupts();
      break;
    }
    if (dt >= maxUs) {
      // Soft timeout: stop the gate-1 ISR from cutting mid-drain, unless it already cut.
      noInterrupts();
      if (!cutDone) { shotActive = false; timedOut = true; }
      interrupts();
      break;
    }
    if (!armOn())           { gateOff(); armDropped = true; break; }
  }
  if (timedOut) {
    int64_t d0 = esp_timer_get_time();
    if (!drainBank()) armDropped = true;
    else drainCapped = (esp_timer_get_time() - d0) >= (int64_t)DRAIN_MAX_US;
  }
  gateOff();  // belt and braces
  if (!cutDone) shotActive = false;  // a late gate-1 interrupt can no longer mark this shot as cut
  int64_t pulseUs = (cutDone ? tCut : esp_timer_get_time()) - tOn;

  // Chronograph: only meaningful if gate 1 gave us a timestamp.
  if (cutDone) {
    int64_t t0 = esp_timer_get_time();
    while (!chronoDone && esp_timer_get_time() - t0 < CHRONO_WAIT_US) { delay(1); }
  }
  shotActive = false;

  delay(20);
  float vAfter = readBankVolts();
  shotCount++;
  lastShotMs = millis();

  // CSV: shot,v_before,v_after,pulse_ms,cutoff,speed_mps
  Serial.printf("%lu,%.1f,%.1f,%.3f,", (unsigned long)shotCount, vBefore, vAfter, pulseUs / 1000.0);
  if (cutDone)        Serial.print(cutByPoll ? "gate1_poll" : "gate1");
  else if (armDropped)Serial.print(timedOut ? "TIMEOUT_ARM_OFF" : "ARM_OFF");
  else if (timedOut)  Serial.print("TIMEOUT_DRAINED");
  Serial.print(",");
  float speed = -1;
  if (cutDone && chronoDone && tChrono > tCut) speed = GATE_SPACING_M / ((tChrono - tCut) / 1e6f);
  if (speed >= V_PLAUSIBLE_MIN && speed <= V_PLAUSIBLE_MAX) {
    Serial.printf("%.2f\n", speed);
  } else {
    Serial.println("NA");
    if (speed > 0) Serial.printf("# speed %.1f m/s is outside %.0f-%.0f m/s: gate 2 noise, or check GATE_SPACING_M\n",
                                 speed, V_PLAUSIBLE_MIN, V_PLAUSIBLE_MAX);
  }
  if (timedOut) {
    armSeenOff = false;   // no next shot until the key is turned OFF and ON again
    timeoutLock = true;   // FIRE light double-blinks until then
    Serial.printf("# WARNING: gate 1 never tripped within %.1f ms. IGBTs held on to drain the bank (%.1f ms total)%s.\n"
                  "# Check the slug sits against the breech stop and gate 1 is aligned, then turn the ARM key OFF and ON\n",
                  maxUs / 1000.0f, pulseUs / 1000.0, drainCapped ? ", drain hit its time cap" : "");
  }
}

// ---------------- setup / loop
void setup() {
  // Gate driver off before anything else. gateOff() writes the output register directly, so it
  // works before pinMode (digitalWrite before pinMode does nothing on core 3.x).
  gateOff();
  pinMode(PIN_GATE_OUT, OUTPUT);
  digitalWrite(PIN_GATE_OUT, LOW);

  if (PIN_LED >= 0) pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_ARM,  INPUT_PULLUP);
  pinMode(PIN_FIRE, INPUT_PULLUP);
  pinMode(PIN_CUTOFF, INPUT);   // external 10k pull-up
  pinMode(PIN_CHRONO, INPUT);   // external 10k pull-up
  analogSetPinAttenuation(PIN_VBANK, ADC_11db);

  int edge = BEAM_BROKEN_HIGH ? RISING : FALLING;
  attachInterrupt(digitalPinToInterrupt(PIN_CUTOFF), isrCutoff, edge);
  attachInterrupt(digitalPinToInterrupt(PIN_CHRONO), isrChrono, edge);

  Serial.begin(115200);
  delay(200);
  Serial.println("# coilgun controller ready");
  if (armOn()) Serial.println("# ARM is on at boot: turn the key OFF, then ON, to enable firing");
  Serial.println("shot,v_before,v_after,pulse_ms,cutoff,speed_mps");
}

void loop() {
  uint32_t now = millis();

  // ARM state: the key only counts as turned OFF after reading OFF for ARM_OFF_MS,
  // so one noise blip on GPIO32 cannot satisfy the "cycle the key" rule.
  bool armed = armOn();
  if (armed) {
    armOffTiming = false;
  } else if (!armOffTiming) {
    armOffTiming = true; armOffSinceMs = now;
  } else if (now - armOffSinceMs >= ARM_OFF_MS) {
    armSeenOff = true;
    timeoutLock = false;
  }
  bool armValid = armed && armSeenOff;

  // Debounced FIRE
  bool raw = firePressedRaw();
  if (raw != fireLastRaw) { fireLastRaw = raw; fireChangedMs = now; }
  bool pressEdge = false;
  if (now - fireChangedMs >= DEBOUNCE_MS && raw != fireStable) {
    fireStable = raw;
    if (fireStable && !fireLatched) pressEdge = true;
    if (!fireStable) fireLatched = false;
  }
  if (!armValid) fireLatched = fireStable;   // pressing FIRE while disarmed never carries over

  // Readiness + LED
  float v = readBankVolts();
  const char* why = notReadyReason(v);
  bool cooling = (lastShotMs != 0) && (now - lastShotMs < COOLDOWN_MS);
  bool vBad = (v < V_MIN_FIRE) || (v > V_MAX_FIRE);
  uint32_t ph = now % 1000;
  if (armed && timeoutLock) setLed(ph < 100 || (ph >= 250 && ph < 350));   // double blink: last shot timed out
  else if (!armValid)       setLed(false);
  else if (vBad)            setLed((now / 100) % 2);   // fast blink: bank voltage out of range
  else if (why || cooling)  setLed((now / 500) % 2);   // slow blink: gate blocked or cooling down
  else                      setLed(true);              // solid: ready

  if (pressEdge) {
    fireLatched = true;   // one shot per press
    if (!armValid)      Serial.println("# refused: not armed");
    else if (cooling)   Serial.println("# refused: cooldown");
    else if (why)       Serial.printf("# refused: %s (%.1f V)\n", why, v);
    else                fireShot(v);
  }

  // Serial: 's' prints status
  if (Serial.available() && Serial.read() == 's') {
    Serial.printf("# bank %.1f V | ARM %s%s | FIRE %s | gate1 %s | gate2 %s | timeout %.1f ms | %s\n",
      v, armed ? "on" : "off", (armed && !armSeenOff) ? " (cycle key)" : "",
      firePressedRaw() ? "pressed" : "up",
      beamBroken(PIN_CUTOFF) ? "BLOCKED" : "clear",
      beamBroken(PIN_CHRONO) ? "BLOCKED" : "clear",
      maxPulseUs(v) / 1000.0f, why ? why : "ready");
  }

  delay(2);
}

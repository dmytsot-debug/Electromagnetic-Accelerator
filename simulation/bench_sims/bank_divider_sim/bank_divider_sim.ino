// Bank-voltage divider simulation (breadboard, ESP32, bench supply, no capacitors)
//
// The bench supply stands in for the bank. A 470 k / 10 k divider with 1 nF
// feeds D34, so the pin sees the supply voltage divided by 48.
//
// Two jobs:
//   1. Calibration. The OLED shows the pin voltage and the computed bank
//      voltage. Compare with the multimeter at 10, 20, 40, 80, 120 V and set CAL.
//   2. Capture rehearsal. When the voltage falls 5 % below its settled value
//      (switch the supply output off), the sketch stores 500 timestamped
//      samples, the same capture the gun uses for the discharge curve.
//
// Libraries: Adafruit SSD1306, Adafruit GFX. Board: ESP32 Dev Module.

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int   PIN_BANK      = 34;              // D34, input only, ADC1
const float DIVIDER_RATIO = (470.0 + 10.0) / 10.0;   // 48
const float CAL           = 1.000;           // meter volts / displayed volts, from your table

const int      N_SAMPLES          = 500;
const uint32_t SAMPLE_INTERVAL_US = 2000;    // sim: 2 ms (1 s window). Gun: 0 (flat out)
const float    DROP_FRACTION      = 0.95;    // capture starts below 95 % of the settled value
const float    MIN_ARM_VOLTS      = 8.0;     // do not arm the capture below this

Adafruit_SSD1306 oled(128, 64, &Wire, -1);

uint32_t tSample[N_SAMPLES];
uint16_t mvSample[N_SAMPLES];
int captures = 0;

float pinMilliVolts(int n) {
  uint32_t sum = 0;
  for (int i = 0; i < n; i++) sum += analogReadMilliVolts(PIN_BANK);
  return (float)sum / n;
}

float bankVolts(float mv) { return mv / 1000.0 * DIVIDER_RATIO * CAL; }

void capture(float settled) {
  uint32_t t0 = micros();
  for (int i = 0; i < N_SAMPLES; i++) {
    tSample[i]  = micros() - t0;
    mvSample[i] = analogReadMilliVolts(PIN_BANK);
    if (SAMPLE_INTERVAL_US) delayMicroseconds(SAMPLE_INTERVAL_US);
  }
  captures++;
  float vEnd = bankVolts(mvSample[N_SAMPLES - 1]);

  Serial.printf("# capture %d: settled %.2f V, %d samples\n", captures, settled, N_SAMPLES);
  Serial.println("t_us,pin_mV,bank_V");
  for (int i = 0; i < N_SAMPLES; i++) {
    Serial.printf("%lu,%u,%.2f\n", (unsigned long)tSample[i], mvSample[i], bankVolts(mvSample[i]));
  }

  oled.clearDisplay();
  oled.setCursor(0, 0);
  oled.printf("CAPTURE %d\n", captures);
  oled.printf("from  %.1f V\n", settled);
  oled.printf("first %.1f V\n", bankVolts(mvSample[0]));
  oled.printf("last  %.1f V\n", vEnd);
  oled.printf("%d pts in %.0f ms\n", N_SAMPLES, tSample[N_SAMPLES - 1] / 1000.0);
  oled.printf("%.0f us per point\n", (float)tSample[N_SAMPLES - 1] / (N_SAMPLES - 1));
  oled.display();
  delay(6000);
}

void setup() {
  Serial.begin(115200);
  analogSetPinAttenuation(PIN_BANK, ADC_11db);   // full range, about 0.15 to 3.1 V
  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED not found at 0x3C; check SDA/SCL. Continuing on serial only.");
  }
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);
  Serial.println("ms,pin_mV,bank_V");
}

void loop() {
  static float settled = 0;        // highest voltage seen since the last capture
  static uint32_t lastDraw = 0;

  float mv = pinMilliVolts(16);
  float v  = bankVolts(mv);

  // The reference only moves up. Any 5 % fall from the highest value seen
  // starts a capture, whether you switch the output off or turn the knob down.
  if (v > settled) settled = v;

  if (settled >= MIN_ARM_VOLTS && v < DROP_FRACTION * settled) {
    capture(settled);
    settled = 0;
    return;
  }

  if (millis() - lastDraw > 300) {
    lastDraw = millis();
    float mvAvg = pinMilliVolts(64);
    float vAvg  = bankVolts(mvAvg);
    oled.clearDisplay();
    oled.setCursor(0, 0);
    oled.println("BANK DIVIDER SIM");
    oled.printf("pin  %.0f mV\n", mvAvg);
    oled.println();
    oled.setTextSize(2);
    oled.printf("%.1f V\n", vAvg);
    oled.setTextSize(1);
    oled.println();
    oled.println(settled >= MIN_ARM_VOLTS ? "capture armed" : "below 8 V: not armed");
    oled.display();
    Serial.printf("%lu,%.0f,%.2f\n", millis(), mvAvg, vAvg);
  }
}

#include "sensors.h"
#include "config.h"
#include "ph_fit.h"
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Preferences.h>

// Calibration in use: starts at the config.h values, replaced by what was measured and saved in flash.
static Calibration cal;

// pH calibration as stored in flash (one blob, so a reset mid-write never mixes old and new values).
struct PhStore {
  float slope, offset;
  uint64_t ts;
  uint8_t count;
  CalPoint pts[2];
};

static OneWire oneWire(PIN_TEMP);
static DallasTemperature ds(&oneWire);

static void loadCalibration() {
  Preferences p; p.begin("aquanode", true);
  if (p.isKey("turbOff")) {
    cal.turbOffsetV = p.getFloat("turbOff", TURB_V_OFFSET);
    cal.turbClearV = p.getFloat("turbClrV", NAN);
    cal.turbTs = p.getULong64("turbTs", 1);   // saved before timestamps existed: still counts as calibrated
    Serial.printf("[sensors] turbidity calibration loaded: offset %+.3f V\n", cal.turbOffsetV);
  }
  PhStore s;
  if (p.isKey("phCal") && p.getBytes("phCal", &s, sizeof s) == sizeof s && s.count <= 2) {
    cal.phSlope = s.slope;
    cal.phOffset = s.offset;
    cal.phTs = s.ts;
    cal.phCount = s.count;
    for (uint8_t i = 0; i < 2; i++) cal.ph[i] = s.pts[i];
    Serial.printf("[sensors] pH calibration loaded: pH = %.3f * V %+.3f (%u buffers)\n", cal.phSlope, cal.phOffset, cal.phCount);
  }
  p.end();
}

void sensorsBegin() {
  analogSetAttenuation(ADC_11db);     // full 0-3.3 V range
  loadCalibration();
#if ENABLE_TEMP
  ds.begin();
  Serial.printf("[sensors] DS18B20 found: %d\n", ds.getDeviceCount());
#endif
}

const Calibration& sensorsCalibration() { return cal; }

// Average the middle half of SAMPLES sorted readings -> module voltage (before divider).
static float readModuleVolts(int pin) {
  uint32_t mv[SAMPLES];
  for (int i = 0; i < SAMPLES; i++) { mv[i] = analogReadMilliVolts(pin); delay(10); }
  std::sort(mv, mv + SAMPLES);
  uint32_t sum = 0;
  for (int i = SAMPLES / 4; i < SAMPLES * 3 / 4; i++) sum += mv[i];
  return (sum / (float)(SAMPLES / 2)) / 1000.0f * DIVIDER_RATIO;
}

Reading sensorsRead() {
  Reading r;
#if ENABLE_TEMP
  ds.requestTemperatures();
  float t = ds.getTempCByIndex(0);
  r.tempC = (t == DEVICE_DISCONNECTED_C) ? NAN : t;
#endif
#if ENABLE_PH
  r.phV = readModuleVolts(PIN_PH);
  r.ph = cal.phSlope * r.phV + cal.phOffset;
#endif
#if ENABLE_TURBIDITY
  float v = readModuleVolts(PIN_TURBIDITY) + cal.turbOffsetV;
  r.turbidityV = v;
  float vc = constrain(v, 2.5f, 4.2f);
  float ntu = -1120.4f * vc * vc + 5742.3f * vc - 4352.9f;   // SEN0189 datasheet curve
  r.turbidityNTU = max(0.0f, ntu);
#endif
  r.ts = nowMs();
  return r;
}

// Probe must be in CLEAR water. Shifts the reading so clear water sits at the top of the
// SEN0189 curve (4.2 V = about 0 NTU) and saves the offset in flash.
String sensorsCalibrateTurbidity() {
#if ENABLE_TURBIDITY
  float raw = readModuleVolts(PIN_TURBIDITY);
  if (raw < 2.5f) {
    Serial.printf("[cal] turbidity failed: reads %.3f V, too low for clear water\n", raw);
    return String("the sensor reads ") + String(raw, 2) +
           " V, too low for clear water: check that the probe is in clean water and plugged in";
  }
  cal.turbOffsetV = 4.2f - raw;
  cal.turbClearV = raw;
  cal.turbTs = nowMs();
  Preferences p; p.begin("aquanode", false);
  p.putFloat("turbOff", cal.turbOffsetV);
  p.putFloat("turbClrV", cal.turbClearV);
  p.putULong64("turbTs", cal.turbTs);
  p.end();
  Serial.printf("[cal] turbidity: clear water = %.3f V -> offset %+.3f V saved. Clear water now reads ~0 NTU.\n", raw, cal.turbOffsetV);
  return "";
#else
  Serial.println("[cal] turbidity failed: sensor disabled (ENABLE_TURBIDITY 0)");
  return "the turbidity sensor is switched off in this firmware";
#endif
}

static void savePh() {
  PhStore s{cal.phSlope, cal.phOffset, cal.phTs, cal.phCount, {cal.ph[0], cal.ph[1]}};
  Preferences p; p.begin("aquanode", false);
  p.putBytes("phCal", &s, sizeof s);
  p.end();
}

String sensorsCalibratePh(float buffer) {
#if ENABLE_PH
  if (isnan(buffer) || buffer < PH_BUFFER_MIN || buffer > PH_BUFFER_MAX) {
    Serial.println("[cal] pH failed: buffer value missing or outside 1-13");
    return "choose the pH printed on the buffer packet (1 to 13)";
  }
  const float v = readModuleVolts(PIN_PH);
  if (v < PROBE_MIN_V || v > PROBE_MAX_V) {
    Serial.printf("[cal] pH failed: probe reads %.3f V\n", v);
    return String("the pH module reads ") + String(v, 2) + " V: check that it is plugged in and powered";
  }
  Calibration next = cal;
  const uint8_t slot = phSlotFor(next, buffer);
  next.ph[slot].buffer = buffer;
  next.ph[slot].v = v;
  next.ph[slot].ts = nowMs();
  if (slot == next.phCount) next.phCount++;
  const char* why = phFit(next.ph, next.phCount, next.phSlope, next.phOffset);
  if (why) {
    Serial.printf("[cal] pH failed: %s\n", why);
    return why;
  }
  next.phTs = next.ph[slot].ts;
  cal = next;
  savePh();
  Serial.printf("[cal] pH %.2f buffer = %.3f V saved. pH fitted: slope %.3f, offset %.3f (%u buffers)\n",
                buffer, v, cal.phSlope, cal.phOffset, cal.phCount);
  return "";
#else
  Serial.println("[cal] pH failed: sensor disabled (ENABLE_PH 0)");
  return "the pH sensor is switched off in this firmware";
#endif
}

void sensorsResetTurbidity() {
  Preferences p; p.begin("aquanode", false);
  p.remove("turbOff"); p.remove("turbClrV"); p.remove("turbTs");
  p.end();
  cal.turbOffsetV = TURB_V_OFFSET;
  cal.turbClearV = NAN;
  cal.turbTs = 0;
  Serial.printf("[cal] turbidity offset back to config.h value (%+.3f V)\n", cal.turbOffsetV);
}

void sensorsResetPh() {
  Preferences p; p.begin("aquanode", false);
  p.remove("phCal");
  p.end();
  cal.phSlope = PH_SLOPE;
  cal.phOffset = PH_OFFSET;
  cal.phTs = 0;
  cal.phCount = 0;
  cal.ph[0] = CalPoint();
  cal.ph[1] = CalPoint();
  Serial.printf("[cal] pH back to config.h values (slope %.2f, offset %.2f)\n", cal.phSlope, cal.phOffset);
}

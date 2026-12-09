// Test board firmware sketch (electronics/testbed/PROCEDURES.md). Arduino-ESP32 3.x on a Seeed XIAO ESP32-C6 or C5.
//
// - Logs INA A (0x41) and INA B (0x44): shunt and bus voltage, continuous, 84 us conversions, as CSV over USB.
// - CAN to RobStride motors through the TCAN1042 (TXD D9, RXD D8), classic CAN 1 Mbps, 29-bit IDs
//   (ACTUATORS.md section 8: bits 28-24 command type, 23-8 data, 7-0 motor ID).
// - Drives the hot-swap input (D3, HS_INP) and the load-step switch (D2, HSL_CMD); reads HS_FLT (D7) and
//   the chopper drive state (D6, low while the chopper is on).
// - Reads the rev B sense-stage outputs (PROCEDURES.md section S): the brake through D6, PR_OK on D10 (high once the
//   rail is within the ready level of the pack) and MID_OK on D1 (high while both 5S packs are above the weak level).
//   Every change of the three is printed at once as an S line, with the NTC reading, so a slow supply ramp marks
//   each threshold.
// - Link test (section L): reads and writes the far-end INA237 (0x40) through the link cable and counts NACKs,
//   timeouts and wrong data.
//
// Commands (one per line): r = start/stop logging, i0/i1 = hot-swap INP, l0/l1 = load switch,
// p<us> = load-switch pulse (scope trigger: TP_HSL_GATE), e<id> = enable, s<id> = stop, t<id> <Nm> = torque
// (operation-control mode, Kp = Kd = 0), v<id> = read VBUS (0x701C), c = print the sense-stage states,
// k<seconds> [kHz] = link test (default 60 s at 100 kHz, the robot's link speed, pdn P13).
//
// The RobStride frame layouts below (types 1, 2, 3, 4, 17) follow the maker's CAN manuals and Python sample;
// check them against the manual of the motor in use before the first run (scaling differs per model).
#include <Wire.h>
#include "driver/twai.h"

const uint8_t INA_ADDR[2] = {0x41, 0x44};
const float SHUNT_OHM = 0.0002f;               // ASR-M-5-0.2F
const uint8_t HOST_ID = 0xFD;
const uint8_t INA_LINK = 0x40;                 // far end of the link cable, the core's INA237 address
const int PIN_HSL = D2, PIN_INP = D3, PIN_CHOP = D6, PIN_FLT = D7, PIN_PR_OK = D10, PIN_MID_OK = D1;
const int PIN_NTC1 = D0;
float TORQUE_MAX = 36.0f;                      // RS06 command limit (ACTUATORS.md section 8); set per model
bool logging = false;
int lastSense = -1;

// ------------------------------------------------------------------ INA237 (SBOSA20A section 7.6)
void inaWrite(uint8_t a, uint8_t reg, uint16_t v) {
  Wire.beginTransmission(a); Wire.write(reg); Wire.write(v >> 8); Wire.write(v & 0xFF); Wire.endTransmission();
}
int16_t inaRead(uint8_t a, uint8_t reg) {
  Wire.beginTransmission(a); Wire.write(reg); Wire.endTransmission(false);
  Wire.requestFrom(a, (uint8_t)2); return (int16_t)((Wire.read() << 8) | Wire.read());
}
void inaSetup(uint8_t a) {
  inaWrite(a, 0x00, 0x0010);                   // CONFIG: ADCRANGE = 1, +-40.96 mV, 1.25 uV/LSB (15 A x 0.2 mohm = 3 mV)
  // ADC_CONFIG: MODE 0xB continuous shunt and bus, VBUSCT 1 (84 us), VSHCT 1 (84 us), VTCT 0, AVG 0
  inaWrite(a, 0x01, (0xB << 12) | (1 << 9) | (1 << 6));
  Serial.printf("# INA 0x%02X manufacturer 0x%04X\n", a, (uint16_t)inaRead(a, 0x3E));   // expect 0x5449
}

// ------------------------------------------------------------------ RobStride CAN
uint16_t toU16(float x, float lo, float hi) { x = constrain(x, lo, hi); return (uint16_t)((x - lo) * 65535.0f / (hi - lo)); }
float fromU16(uint16_t u, float lo, float hi) { return lo + u * (hi - lo) / 65535.0f; }

void canSend(uint8_t type, uint16_t data, uint8_t id, const uint8_t *b) {
  twai_message_t m = {}; m.extd = 1; m.identifier = ((uint32_t)type << 24) | ((uint32_t)data << 8) | id;
  m.data_length_code = 8; memcpy(m.data, b, 8); twai_transmit(&m, pdMS_TO_TICKS(5));
}
void motorEnable(uint8_t id) { uint8_t b[8] = {0}; canSend(3, HOST_ID, id, b); }
void motorStop(uint8_t id)   { uint8_t b[8] = {0}; canSend(4, HOST_ID, id, b); }
void motorTorque(uint8_t id, float nm) {         // type 1: torque in the ID's data field; angle, speed, Kp, Kd in the payload
  uint8_t b[8] = {0x7F, 0xFF, 0x7F, 0xFF, 0, 0, 0, 0};   // mid-scale angle and speed, Kp = Kd = 0
  canSend(1, toU16(nm, -TORQUE_MAX, TORQUE_MAX), id, b);
}
void motorReadParam(uint8_t id, uint16_t index) {  // type 17: index little-endian in bytes 0-1
  uint8_t b[8] = {(uint8_t)(index & 0xFF), (uint8_t)(index >> 8), 0, 0, 0, 0, 0, 0}; canSend(17, HOST_ID, id, b);
}
void canPoll() {
  twai_message_t m;
  while (twai_receive(&m, 0) == ESP_OK) {
    uint8_t type = (m.identifier >> 24) & 0x1F, id = (m.identifier >> 8) & 0xFF;
    if (type == 2) {                               // feedback: angle, speed, torque (big-endian u16), temperature x10
      uint16_t a = (m.data[0] << 8) | m.data[1], w = (m.data[2] << 8) | m.data[3], q = (m.data[4] << 8) | m.data[5];
      uint16_t faults = (m.identifier >> 16) & 0x3F;
      Serial.printf("C,%lu,%u,%.4f,%.3f,%.3f,%.1f,0x%02X\n", micros(), id, fromU16(a, -12.566f, 12.566f),
                    fromU16(w, -50.0f, 50.0f), fromU16(q, -TORQUE_MAX, TORQUE_MAX), ((m.data[6] << 8) | m.data[7]) / 10.0f, faults);
    } else if (type == 17) {
      float v; memcpy(&v, &m.data[4], 4);
      Serial.printf("P,%lu,%u,0x%02X%02X,%.3f\n", micros(), id, m.data[1], m.data[0], v);
    }
  }
}

// ------------------------------------------------------------------ setup and loop
void setup() {
  Serial.begin(921600);
  pinMode(PIN_HSL, OUTPUT); digitalWrite(PIN_HSL, LOW);   // load switch off
  pinMode(PIN_INP, OUTPUT); digitalWrite(PIN_INP, LOW);   // hot-swap off
  pinMode(PIN_CHOP, INPUT); pinMode(PIN_FLT, INPUT);
  pinMode(PIN_PR_OK, INPUT); pinMode(PIN_MID_OK, INPUT);         // 10 k pull-ups to 3.3 V on the board
  analogReadResolution(12);
  Wire.begin(); Wire.setClock(400000);                     // 2.2 k pull-ups (the logic board values): fast mode
  for (uint8_t a : INA_ADDR) inaSetup(a);
  Wire.beginTransmission(INA_LINK);
  Serial.printf("# link INA 0x40 %s\n", Wire.endTransmission() == 0 ? "answers (cable fitted)" : "absent (no cable)");
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT((gpio_num_t)D9, (gpio_num_t)D8, TWAI_MODE_NORMAL);
  twai_timing_config_t t = TWAI_TIMING_CONFIG_1MBITS();
  twai_filter_config_t f = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  Serial.printf("# TWAI install %d start %d\n", twai_driver_install(&g, &t, &f), twai_start());
  Serial.println("# I,t_us,ina,vshunt_uV,i_A,vbus_V,chop_on,hs_flt");
  Serial.println("# S,t_us,chop_on,pr_ok,mid_ok,ntc1_counts");
}

void logInas() {
  for (int k = 0; k < 2; k++) {
    float vsh = inaRead(INA_ADDR[k], 0x04) * 1.25f;          // uV (ADCRANGE 1)
    float vbus = (uint16_t)inaRead(INA_ADDR[k], 0x05) * 0.003125f;
    float amps = vsh * 1e-6f / SHUNT_OHM;
    Serial.printf("I,%lu,%c,%.1f,%.3f,%.4f,%d,%d\n", micros(), 'A' + k, vsh, amps, vbus, !digitalRead(PIN_CHOP), digitalRead(PIN_FLT));
    if (fabsf(amps) > 15.0f) Serial.printf("# WARNING port %c above 15 A\n", 'A' + k);
  }
}

// ------------------------------------------------------------------ rev B sense stages
int senseState() { return (!digitalRead(PIN_CHOP)) | (digitalRead(PIN_PR_OK) << 1) | (digitalRead(PIN_MID_OK) << 2); }
void senseReport(int st) {
  Serial.printf("S,%lu,%d,%d,%d,%u\n", micros(), st & 1, (st >> 1) & 1, (st >> 2) & 1, analogRead(PIN_NTC1));
}

// ------------------------------------------------------------------ link test (PROCEDURES.md section L)
// Each round: read MANUFACTURER_ID (0x3E, 0x5449) and DEVICE_ID (0x3F, compared with its first reading), write
// SHUNT_CAL (0x02) with a changing 15-bit pattern and read it back. Wire.endTransmission codes (Arduino-ESP32 3.x):
// 2 = address NACK, 3 = data NACK, 4 = other bus error, 5 = timeout.
struct LinkCount { uint32_t rounds, addrNack, dataNack, busErr, timeout, shortRead, wrongData; };
int linkRead(uint16_t reg, uint16_t &v, LinkCount &n) {
  Wire.beginTransmission(INA_LINK); Wire.write((uint8_t)reg);
  int e = Wire.endTransmission(false);
  if (e) { if (e == 2) n.addrNack++; else if (e == 3) n.dataNack++; else if (e == 5) n.timeout++; else n.busErr++; return e; }
  if (Wire.requestFrom(INA_LINK, (uint8_t)2) != 2) { n.shortRead++; return 6; }
  uint8_t hi = Wire.read(); v = (hi << 8) | Wire.read(); return 0;   // high byte first, in order
}
int linkWrite(uint16_t reg, uint16_t v, LinkCount &n) {
  Wire.beginTransmission(INA_LINK); Wire.write((uint8_t)reg); Wire.write(v >> 8); Wire.write(v & 0xFF);
  int e = Wire.endTransmission();
  if (e == 2) n.addrNack++; else if (e == 3) n.dataNack++; else if (e == 5) n.timeout++; else if (e) n.busErr++;
  return e;
}
void linkTest(uint32_t seconds, uint32_t khz) {
  Wire.setClock(khz * 1000); LinkCount n = {}; uint16_t id0 = 0, v = 0;
  if (linkRead(0x3F, id0, n)) { Serial.println("# link: no answer from 0x40; check the cable"); Wire.setClock(400000); return; }
  Serial.printf("# link test %lu s at %lu kHz, DEVICE_ID 0x%04X\n", seconds, khz, id0);
  Serial.println("# L,t_s,rounds,addr_nack,data_nack,bus_err,timeout,short_read,wrong_data,inaA_i_A");
  uint32_t t0 = millis(), tp = t0;
  while (millis() - t0 < seconds * 1000UL) {
    uint16_t pat = (uint16_t)(n.rounds * 2654435761UL >> 17) & 0x7FFF;
    if (!linkRead(0x3E, v, n) && v != 0x5449) n.wrongData++;
    if (!linkRead(0x3F, v, n) && v != id0) n.wrongData++;
    if (!linkWrite(0x02, pat, n) && !linkRead(0x02, v, n) && v != pat) n.wrongData++;
    n.rounds++;
    if (millis() - tp >= 1000) {
      tp += 1000; float ia = inaRead(INA_ADDR[0], 0x04) * 1.25e-6f / SHUNT_OHM;
      Serial.printf("L,%lu,%lu,%lu,%lu,%lu,%lu,%lu,%lu,%.2f\n", (tp - t0) / 1000, n.rounds, n.addrNack, n.dataNack,
                    n.busErr, n.timeout, n.shortRead, n.wrongData, ia);
    }
    if (Serial.available()) break;                    // any input ends the test
  }
  uint32_t bad = n.addrNack + n.dataNack + n.busErr + n.timeout + n.shortRead + n.wrongData;
  Serial.printf("# link result: %lu rounds (%lu transactions), %lu errors: %s\n", n.rounds, n.rounds * 4, bad, bad ? "FAIL" : "pass");
  Wire.setClock(400000);
}

void command(String s) {
  char c = s.charAt(0); String a = s.substring(1); a.trim();
  if (c == 'r') logging = !logging;
  else if (c == 'i') digitalWrite(PIN_INP, a.toInt() ? HIGH : LOW);
  else if (c == 'l') digitalWrite(PIN_HSL, a.toInt() ? HIGH : LOW);
  else if (c == 'p') { digitalWrite(PIN_HSL, HIGH); delayMicroseconds(a.toInt()); digitalWrite(PIN_HSL, LOW); }
  else if (c == 'e') motorEnable(a.toInt());
  else if (c == 's') motorStop(a.toInt());
  else if (c == 't') { int sp = a.indexOf(' '); motorTorque(a.substring(0, sp).toInt(), a.substring(sp + 1).toFloat()); }
  else if (c == 'v') motorReadParam(a.toInt(), 0x701C);
  else if (c == 'n') Serial.printf("# NTC1 %u (12-bit, 10k pull-up)\n", analogRead(PIN_NTC1));
  else if (c == 'c') senseReport(senseState());
  else if (c == 'k') { int sp = a.indexOf(' '); uint32_t sec = a.length() ? a.toInt() : 60;
                       uint32_t khz = sp > 0 ? a.substring(sp + 1).toInt() : 100; linkTest(sec ? sec : 60, khz ? khz : 100); }
}

void loop() {
  if (Serial.available()) command(Serial.readStringUntil('\n'));
  canPoll();
  int st = senseState();
  if (st != lastSense) { senseReport(st); lastSense = st; }
  if (logging) logInas();
}

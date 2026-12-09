// Test board firmware sketch (electronics/testbed/PROCEDURES.md). Arduino-ESP32 3.x on a Seeed XIAO ESP32-C6 or C5.
//
// - Logs INA A (0x41) and INA B (0x44): shunt and bus voltage, continuous, 84 us conversions, as CSV over USB.
// - CAN to RobStride motors through the TCAN1042 (TXD D9, RXD D8), classic CAN 1 Mbps, 29-bit IDs
//   (ACTUATORS.md section 8: bits 28-24 command type, 23-8 data, 7-0 motor ID).
// - Drives the hot-swap input (D3, HS_INP) and the load-step switch (D2, HSL_CMD); reads HS_FLT (D7) and
//   the chopper drive state (D6, low while the chopper is on). D10 is a scope trigger.
//
// Commands (one per line): r = start/stop logging, i0/i1 = hot-swap INP, l0/l1 = load switch,
// p<us> = load-switch pulse (with trigger), e<id> = enable, s<id> = stop, t<id> <Nm> = torque (operation-control
// mode, Kp = Kd = 0), v<id> = read VBUS (0x701C).
//
// The RobStride frame layouts below (types 1, 2, 3, 4, 17) follow the maker's CAN manuals and Python sample;
// check them against the manual of the motor in use before the first run (scaling differs per model).
#include <Wire.h>
#include "driver/twai.h"

const uint8_t INA_ADDR[2] = {0x41, 0x44};
const float SHUNT_OHM = 0.0002f;               // ASR-M-5-0.2F
const uint8_t HOST_ID = 0xFD;
const int PIN_HSL = D2, PIN_INP = D3, PIN_CHOP = D6, PIN_FLT = D7, PIN_TRIG = D10;
const int PIN_NTC1 = D0, PIN_NTC2 = D1;
float TORQUE_MAX = 36.0f;                      // RS06 command limit (ACTUATORS.md section 8); set per model
bool logging = false;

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
  pinMode(PIN_TRIG, OUTPUT); digitalWrite(PIN_TRIG, LOW);
  pinMode(PIN_CHOP, INPUT); pinMode(PIN_FLT, INPUT);
  analogReadResolution(12);
  Wire.begin(); Wire.setClock(400000);                     // 4.7 k pull-ups: fast mode
  for (uint8_t a : INA_ADDR) inaSetup(a);
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT((gpio_num_t)D9, (gpio_num_t)D8, TWAI_MODE_NORMAL);
  twai_timing_config_t t = TWAI_TIMING_CONFIG_1MBITS();
  twai_filter_config_t f = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  Serial.printf("# TWAI install %d start %d\n", twai_driver_install(&g, &t, &f), twai_start());
  Serial.println("# I,t_us,ina,vshunt_uV,i_A,vbus_V,chop_on,hs_flt");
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

void command(String s) {
  char c = s.charAt(0); String a = s.substring(1); a.trim();
  if (c == 'r') logging = !logging;
  else if (c == 'i') digitalWrite(PIN_INP, a.toInt() ? HIGH : LOW);
  else if (c == 'l') digitalWrite(PIN_HSL, a.toInt() ? HIGH : LOW);
  else if (c == 'p') { digitalWrite(PIN_TRIG, HIGH); digitalWrite(PIN_HSL, HIGH); delayMicroseconds(a.toInt());
                       digitalWrite(PIN_HSL, LOW); digitalWrite(PIN_TRIG, LOW); }
  else if (c == 'e') motorEnable(a.toInt());
  else if (c == 's') motorStop(a.toInt());
  else if (c == 't') { int sp = a.indexOf(' '); motorTorque(a.substring(0, sp).toInt(), a.substring(sp + 1).toFloat()); }
  else if (c == 'v') motorReadParam(a.toInt(), 0x701C);
  else if (c == 'n') Serial.printf("# NTC1 %u NTC2 %u (12-bit, 10k pull-up)\n", analogRead(PIN_NTC1), analogRead(PIN_NTC2));
}

void loop() {
  if (Serial.available()) command(Serial.readStringUntil('\n'));
  canPoll();
  if (logging) logInas();
}

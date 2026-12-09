// Test board firmware (electronics/testbed/PROCEDURES.md), ESP-IDF 6.1, Seeed XIAO ESP32-C6 (or C5).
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
// Commands (one per line, over the USB-Serial-JTAG console): r = start/stop logging, i0/i1 = hot-swap INP,
// l0/l1 = load switch, p<us> = load-switch pulse (scope trigger: TP_HSL_GATE), e<id> = enable, s<id> = stop,
// t<id> <Nm> = torque (operation-control mode, Kp = Kd = 0), v<id> = read VBUS (0x701C), c = print the sense-stage
// states, n = print the NTC, u<mV> = the 3.3 V rail as read on TP_3V3 (for the NTC), k<seconds> [kHz] = link test
// (default 60 s at 100 kHz, the robot's link speed, pdn P13).
//
// The RobStride frame layouts below (types 1, 2, 3, 4, 17) follow the maker's CAN manuals and Python sample;
// check them against the manual of the motor in use before the first run (scaling differs per model).
#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_attr.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "esp_twai.h"
#include "esp_twai_onchip.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

// ------------------------------------------------------------------ XIAO pins (testbed/netlist.csv U_XIAO)
// GPIO behind each XIAO pin: Seeed's pin maps, as tabled in electronics/reviews/readiness/MCU-PINS.md.
#if CONFIG_IDF_TARGET_ESP32C6
enum { D0 = 0, D1 = 1, D2 = 2, D3 = 21, D4 = 22, D5 = 23, D6 = 16, D7 = 17, D8 = 19, D9 = 20, D10 = 18 };
#elif CONFIG_IDF_TARGET_ESP32C5
enum { D0 = 1, D1 = 0, D2 = 25, D3 = 7, D4 = 23, D5 = 24, D6 = 11, D7 = 12, D8 = 8, D9 = 9, D10 = 10 };
#else
#error "the test board carries a XIAO ESP32-C6 or C5"
#endif
#define PIN_NTC1   D0    // NTC1: 10k B3950 bead to ground, 10k pull-up to 3.3 V
#define PIN_MID_OK D1    // MID_OK: open outputs, 10k pull-up to 3.3 V
#define PIN_HSL    D2    // HSL_CMD: load-step switch (R_HSL_PD holds it off)
#define PIN_INP    D3    // HS_INP_IO: hot-swap INP through 1k (R_HS_INP_PD holds it off)
#define PIN_SDA    D4
#define PIN_SCL    D5
#define PIN_CHOP   D6    // CHOP_SENSE_IO: low while the chopper is on (R_CHOP_SENSE 1k in series)
#define PIN_FLT    D7    // HS_FLT: TPS48111 FLT_I, 10k pull-up
#define PIN_CAN_RX D8    // TCAN1042 RXD
#define PIN_CAN_TX D9    // TCAN1042 TXD, 10k pull-up (recessive while booting)
#define PIN_PR_OK  D10   // PR_OK: open output, 10k pull-up to 3.3 V

static const uint16_t INA_ADDR[2] = {0x41, 0x44};
#define INA_LINK   0x40               // far end of the link cable, the core's INA238 address
#define SHUNT_OHM  0.0002f            // ASR-M-5-0.2F
#define HOST_ID    0xFD
#define INA_KHZ    400                // INA A and B: 2.2 k pull-ups (the logic board values), fast mode
#define I2C_XFER_MS 10
static float TORQUE_MAX = 36.0f;      // RS06 command limit (ACTUATORS.md section 8); set per model
static float V3V3_MV = 3300.0f;       // the NTC pull-up rail; set it from a DMM reading on TP_3V3 with u<mV>

static i2c_master_bus_handle_t i2c_bus;
static i2c_master_dev_handle_t ina_dev[2], link_dev;
static twai_node_handle_t can;
static adc_oneshot_unit_handle_t adc;
static adc_cali_handle_t adc_cali;
static adc_channel_t ntc_chan;
static bool logging;
static int last_sense = -1;

static inline uint64_t now_us(void) { return (uint64_t)esp_timer_get_time(); }

// ------------------------------------------------------------------ INA237 (TI SBOSA20A, May 2022, section 7.6)
// Registers (table 7-3): 0x00 CONFIG, 0x01 ADC_CONFIG, 0x02 SHUNT_CAL (bit 15 reserved, reads 0), 0x04 VSHUNT,
// 0x05 VBUS, 0x3E MANUFACTURER_ID (reads 0x5449, "TI"). Registers are 16 bits, high byte first; a read sets the
// pointer and then reads from it (section 7.5.1.1). The INA237 does not stretch the clock (figure 7-7 note B).
// LSBs (section 6.5): VSHUNT 1.25 uV with ADCRANGE = 1, VBUS 3.125 mV.
static esp_err_t ina_write(i2c_master_dev_handle_t d, uint8_t reg, uint16_t v)
{
    uint8_t b[3] = {reg, (uint8_t)(v >> 8), (uint8_t)(v & 0xFF)};
    return i2c_master_transmit(d, b, sizeof b, I2C_XFER_MS);
}

static esp_err_t ina_read(i2c_master_dev_handle_t d, uint8_t reg, uint16_t *v)
{
    uint8_t b[2];
    esp_err_t e = i2c_master_transmit_receive(d, &reg, 1, b, sizeof b, I2C_XFER_MS);
    if (e == ESP_OK) *v = (uint16_t)((b[0] << 8) | b[1]);
    return e;
}

static i2c_master_dev_handle_t add_dev(uint16_t addr, uint32_t khz)
{
    i2c_device_config_t c = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = addr,
        .scl_speed_hz = khz * 1000,
        .scl_wait_us = 2000,          // SCL stalled 2 ms: a bus fault, since no device here stretches the clock
    };
    i2c_master_dev_handle_t d;
    ESP_ERROR_CHECK(i2c_master_bus_add_device(i2c_bus, &c, &d));
    return d;
}

static void ina_setup(int k)
{
    // CONFIG: ADCRANGE = 1, +-40.96 mV, 1.25 uV/LSB (15 A x 0.2 mohm = 3 mV)
    esp_err_t e = ina_write(ina_dev[k], 0x00, 0x0010);
    // ADC_CONFIG (table 7-6): MODE 0xB continuous shunt and bus, VBUSCT 1 (84 us), VSHCT 1 (84 us), VTCT 0, AVG 0
    if (e == ESP_OK) e = ina_write(ina_dev[k], 0x01, (0xB << 12) | (1 << 9) | (1 << 6));
    uint16_t id = 0;
    if (e == ESP_OK) e = ina_read(ina_dev[k], 0x3E, &id);
    if (e == ESP_OK) printf("# INA 0x%02X manufacturer 0x%04X\n", INA_ADDR[k], id);   // expect 0x5449
    else printf("# INA 0x%02X absent (%s): check its address strap and the I2C bus\n", INA_ADDR[k], esp_err_to_name(e));
}

// ------------------------------------------------------------------ RobStride CAN (TWAI, on-chip node)
// twai_node_transmit keeps a pointer to the frame and its buffer until the frame has left (ESP-IDF TWAI guide), so
// frames go out from a ring of slots. At most TX_DEPTH + 1 frames are in flight (the queue and the one being sent),
// they leave in order (all at one priority), and a slot is reused only after TX_SLOTS later frames were queued.
#define TX_DEPTH 4
#define TX_SLOTS 8
static twai_frame_t tx_frame[TX_SLOTS];
static uint8_t tx_buf[TX_SLOTS][8];
static unsigned tx_next;

typedef struct { uint64_t t_us; uint32_t id; uint8_t len; uint8_t d[8]; } can_rx_t;
static QueueHandle_t can_rxq;
static volatile uint32_t can_tx_failed, can_rx_lost;
static volatile int can_state = -1;

static bool IRAM_ATTR can_rx_cb(twai_node_handle_t h, const twai_rx_done_event_data_t *ed, void *ctx)
{
    can_rx_t m = {.t_us = now_us()};
    twai_frame_t f = {.buffer = m.d, .buffer_len = sizeof m.d};
    BaseType_t woken = pdFALSE;
    if (twai_node_receive_from_isr(h, &f) == ESP_OK) {
        m.id = f.header.id;
        m.len = (uint8_t)(f.header.dlc > 8 ? 8 : f.header.dlc);
        if (xQueueSendFromISR(can_rxq, &m, &woken) != pdTRUE) can_rx_lost++;
    }
    return woken == pdTRUE;
}

static bool IRAM_ATTR can_tx_cb(twai_node_handle_t h, const twai_tx_done_event_data_t *ed, void *ctx)
{
    if (!ed->is_tx_success) can_tx_failed++;
    return false;
}

static bool IRAM_ATTR can_state_cb(twai_node_handle_t h, const twai_state_change_event_data_t *ed, void *ctx)
{
    can_state = ed->new_sta;
    return false;
}

static void can_setup(void)
{
    can_rxq = xQueueCreate(64, sizeof(can_rx_t));
    twai_onchip_node_config_t c = {
        .io_cfg = {.tx = PIN_CAN_TX, .rx = PIN_CAN_RX, .quanta_clk_out = -1, .bus_off_indicator = -1},
        .bit_timing = {.bitrate = 1000000},
        // A frame no motor acknowledges is dropped after 16 tries (about 2 ms at 1 Mbps) and counted, rather than
        // retried for ever ahead of every later command.
        .fail_retry_cnt = 15,
        .tx_queue_depth = TX_DEPTH,
    };
    esp_err_t e = twai_new_node_onchip(&c, &can);
    if (e == ESP_OK) {
        twai_event_callbacks_t cb = {.on_rx_done = can_rx_cb, .on_tx_done = can_tx_cb, .on_state_change = can_state_cb};
        e = twai_node_register_event_callbacks(can, &cb, NULL);
    }
    if (e == ESP_OK) e = twai_node_enable(can);
    printf("# TWAI 1 Mbps, 29-bit IDs, TX D9 RX D8: %s\n", esp_err_to_name(e));
    if (e != ESP_OK) can = NULL;
}

static uint16_t to_u16(float x, float lo, float hi)
{
    x = x < lo ? lo : x > hi ? hi : x;
    return (uint16_t)((x - lo) * 65535.0f / (hi - lo));
}
static float from_u16(uint16_t u, float lo, float hi) { return lo + u * (hi - lo) / 65535.0f; }

static void can_send(uint8_t type, uint16_t data, uint8_t id, const uint8_t b[8])
{
    if (!can) { printf("# CAN not running\n"); return; }
    unsigned k = tx_next % TX_SLOTS;
    memcpy(tx_buf[k], b, 8);
    tx_frame[k] = (twai_frame_t){
        .header = {.id = ((uint32_t)type << 24) | ((uint32_t)data << 8) | id, .dlc = 8, .ide = 1},
        .buffer = tx_buf[k],
        .buffer_len = 8,
    };
    esp_err_t e = twai_node_transmit(can, &tx_frame[k], 5);
    if (e == ESP_OK) tx_next++;
    else printf("# CAN send type %u to %u: %s\n", type, id, esp_err_to_name(e));
}

static void motor_enable(uint8_t id) { uint8_t b[8] = {0}; can_send(3, HOST_ID, id, b); }
static void motor_stop(uint8_t id)   { uint8_t b[8] = {0}; can_send(4, HOST_ID, id, b); }
static void motor_torque(uint8_t id, float nm)  // type 1: torque in the ID's data field; angle, speed, Kp, Kd in the payload
{
    uint8_t b[8] = {0x7F, 0xFF, 0x7F, 0xFF, 0, 0, 0, 0};   // mid-scale angle and speed, Kp = Kd = 0
    can_send(1, to_u16(nm, -TORQUE_MAX, TORQUE_MAX), id, b);
}
static void motor_read_param(uint8_t id, uint16_t index)  // type 17: index little-endian in bytes 0-1
{
    uint8_t b[8] = {(uint8_t)(index & 0xFF), (uint8_t)(index >> 8), 0, 0, 0, 0, 0, 0};
    can_send(17, HOST_ID, id, b);
}

static void can_poll(void)
{
    can_rx_t m;
    while (xQueueReceive(can_rxq, &m, 0) == pdTRUE) {
        uint8_t type = (m.id >> 24) & 0x1F, id = (m.id >> 8) & 0xFF;
        if (type == 2 && m.len == 8) {   // feedback: angle, speed, torque (big-endian u16), temperature x10
            uint16_t a = (m.d[0] << 8) | m.d[1], w = (m.d[2] << 8) | m.d[3], q = (m.d[4] << 8) | m.d[5];
            unsigned faults = (m.id >> 16) & 0x3F;
            printf("C,%" PRIu64 ",%u,%.4f,%.3f,%.3f,%.1f,0x%02X\n", m.t_us, id, from_u16(a, -12.566f, 12.566f),
                   from_u16(w, -50.0f, 50.0f), from_u16(q, -TORQUE_MAX, TORQUE_MAX), ((m.d[6] << 8) | m.d[7]) / 10.0f, faults);
        } else if (type == 17 && m.len == 8) {
            float v;
            memcpy(&v, &m.d[4], 4);
            printf("P,%" PRIu64 ",%u,0x%02X%02X,%.3f\n", m.t_us, id, m.d[1], m.d[0], v);
        }
    }
    static uint32_t failed_seen, lost_seen;
    if (can_tx_failed != failed_seen) { failed_seen = can_tx_failed; printf("# CAN frames unacknowledged: %" PRIu32 "\n", failed_seen); }
    if (can_rx_lost != lost_seen) { lost_seen = can_rx_lost; printf("# CAN frames lost (receive queue full): %" PRIu32 "\n", lost_seen); }
    int st = can_state;
    if (st >= 0) {
        static const char *name[] = {"error active", "error warning", "error passive", "bus off"};
        can_state = -1;
        printf("# TWAI %s\n", name[st & 3]);
        if (st == TWAI_ERROR_BUS_OFF) twai_node_recover(can);
    }
}

// ------------------------------------------------------------------ NTC1 (ADC oneshot, calibrated)
static void ntc_setup(void)
{
    adc_unit_t unit;
    ESP_ERROR_CHECK(adc_oneshot_io_to_channel(PIN_NTC1, &unit, &ntc_chan));
    adc_oneshot_unit_init_cfg_t u = {.unit_id = unit};
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&u, &adc));
    adc_oneshot_chan_cfg_t c = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_12};   // 0 to about 3.3 V
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, ntc_chan, &c));
    adc_cali_curve_fitting_config_t k = {.unit_id = unit, .chan = ntc_chan, .atten = c.atten, .bitwidth = c.bitwidth};
    esp_err_t e = adc_cali_create_scheme_curve_fitting(&k, &adc_cali);
    if (e != ESP_OK) { adc_cali = NULL; printf("# ADC calibration unavailable (%s): NTC readings are uncalibrated\n", esp_err_to_name(e)); }
}

// The bead's voltage in mV, and its temperature from the divider (10k to the rail) and B = 3950:
// R = 10k x V / (V3V3 - V), T = 1 / (1/298.15 + ln(R/10k)/3950) K.
static int ntc_mv(void)
{
    int raw = 0, mv = 0;
    if (adc_oneshot_read(adc, ntc_chan, &raw) != ESP_OK) return -1;
    if (adc_cali && adc_cali_raw_to_voltage(adc_cali, raw, &mv) == ESP_OK) return mv;
    return raw * 3300 / 4095;
}
static float ntc_c(int mv)
{
    if (mv <= 0 || mv >= V3V3_MV) return NAN;
    float r = 10000.0f * mv / (V3V3_MV - mv);
    return 1.0f / (1.0f / 298.15f + logf(r / 10000.0f) / 3950.0f) - 273.15f;
}

// ------------------------------------------------------------------ INA A and B log
static void log_inas(void)
{
    for (int k = 0; k < 2; k++) {
        uint16_t sh, bus;
        esp_err_t e = ina_read(ina_dev[k], 0x04, &sh);
        if (e == ESP_OK) e = ina_read(ina_dev[k], 0x05, &bus);
        if (e != ESP_OK) { printf("# INA %c read: %s\n", 'A' + k, esp_err_to_name(e)); continue; }
        float vsh = (int16_t)sh * 1.25f;                     // uV (ADCRANGE 1)
        float vbus = bus * 0.003125f;
        float amps = vsh * 1e-6f / SHUNT_OHM;
        printf("I,%" PRIu64 ",%c,%.1f,%.3f,%.4f,%d,%d\n", now_us(), 'A' + k, vsh, amps, vbus,
               !gpio_get_level(PIN_CHOP), gpio_get_level(PIN_FLT));
        if (fabsf(amps) > 15.0f) printf("# WARNING port %c above 15 A\n", 'A' + k);
    }
}

// ------------------------------------------------------------------ rev B sense stages
static int sense_state(void)
{
    return (!gpio_get_level(PIN_CHOP)) | (gpio_get_level(PIN_PR_OK) << 1) | (gpio_get_level(PIN_MID_OK) << 2);
}
static void sense_report(int st)
{
    int mv = ntc_mv();
    printf("S,%" PRIu64 ",%d,%d,%d,%d,%.1f\n", now_us(), st & 1, (st >> 1) & 1, (st >> 2) & 1, mv, ntc_c(mv));
}

// ------------------------------------------------------------------ link test (PROCEDURES.md section L)
// Each round: read MANUFACTURER_ID (0x3E, 0x5449) and ADC_CONFIG (0x01, compared with its first reading), write
// SHUNT_CAL (0x02) with a changing 15-bit pattern and read it back: four transactions.
// The IDF 6.1 master driver returns ESP_ERR_INVALID_RESPONSE both for a NACK and for its SCL timeout (i2c_master.c),
// so the time a failed transaction took separates them. A NACK, or a bit the master reads back wrong (lost
// arbitration, which with one master on the bus is a corrupted bit), ends the transaction within its own length,
// under 50 clocks (0.5 ms at 100 kHz, 1 ms at 50 kHz). A timeout takes the 2 ms of scl_wait_us or the 10 ms transfer
// limit. So a failure under 2 ms is counted as a NACK, a longer one or ESP_ERR_TIMEOUT as a timeout, and any other
// code as "other".
typedef struct { uint32_t rounds, nack, timeout, other, wrong; } link_count_t;

static esp_err_t link_count(esp_err_t e, uint64_t t0, link_count_t *n)
{
    if (e == ESP_OK) return e;
    if (e == ESP_ERR_TIMEOUT || (e == ESP_ERR_INVALID_RESPONSE && now_us() - t0 >= 2000)) n->timeout++;
    else if (e == ESP_ERR_INVALID_RESPONSE) n->nack++;
    else n->other++;
    return e;
}
static esp_err_t link_read(uint8_t reg, uint16_t *v, link_count_t *n)
{
    uint64_t t0 = now_us();
    return link_count(ina_read(link_dev, reg, v), t0, n);
}
static esp_err_t link_write(uint8_t reg, uint16_t v, link_count_t *n)
{
    uint64_t t0 = now_us();
    return link_count(ina_write(link_dev, reg, v), t0, n);
}

static bool console_has_input(void);

static void link_test(uint32_t seconds, uint32_t khz)
{
    if (khz < 50 || khz > 1000) { printf("# link: speed %" PRIu32 " kHz outside 50-1000\n", khz); return; }
    ESP_ERROR_CHECK(i2c_master_bus_rm_device(link_dev));
    link_dev = add_dev(INA_LINK, khz);
    link_count_t n = {0};
    uint16_t cfg0 = 0, v = 0;
    esp_log_level_set("i2c.master", ESP_LOG_NONE);   // the counts replace the driver's per-error log lines
    if (link_read(0x01, &cfg0, &n) != ESP_OK) {
        printf("# link: no answer from 0x40; check the cable\n");
    } else {
        printf("# link test %" PRIu32 " s at %" PRIu32 " kHz, ADC_CONFIG 0x%04X\n", seconds, khz, cfg0);
        printf("# L,t_s,rounds,nack,timeout,other,wrong_data,inaA_i_A\n");
        uint64_t t0 = now_us(), tp = t0;
        while (now_us() - t0 < (uint64_t)seconds * 1000000u) {
            uint16_t pat = (uint16_t)((n.rounds * 2654435761u) >> 17) & 0x7FFF;
            if (link_read(0x3E, &v, &n) == ESP_OK && v != 0x5449) n.wrong++;
            if (link_read(0x01, &v, &n) == ESP_OK && v != cfg0) n.wrong++;
            if (link_write(0x02, pat, &n) == ESP_OK && link_read(0x02, &v, &n) == ESP_OK && v != pat) n.wrong++;
            n.rounds++;
            if (now_us() - tp >= 1000000u) {
                tp += 1000000u;
                uint16_t sh = 0;
                float ia = ina_read(ina_dev[0], 0x04, &sh) == ESP_OK ? (int16_t)sh * 1.25e-6f / SHUNT_OHM : NAN;
                printf("L,%" PRIu64 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%.2f\n", (tp - t0) / 1000000u,
                       n.rounds, n.nack, n.timeout, n.other, n.wrong, ia);
            }
            if (console_has_input()) break;   // any input ends the test
        }
        uint32_t bad = n.nack + n.timeout + n.other + n.wrong;
        printf("# link result: %" PRIu32 " rounds (%" PRIu32 " transactions), %" PRIu32 " errors: %s\n", n.rounds,
               n.rounds * 4, bad, bad ? "FAIL" : "pass");
    }
    esp_log_level_set("i2c.master", CONFIG_LOG_DEFAULT_LEVEL);
    ESP_ERROR_CHECK(i2c_master_bus_rm_device(link_dev));
    link_dev = add_dev(INA_LINK, 100);
}

// ------------------------------------------------------------------ console (USB-Serial-JTAG)
static char line[96];
static size_t line_len;
static bool pending_input;

static bool console_has_input(void)
{
    char c;
    if (usb_serial_jtag_read_bytes(&c, 1, 0) > 0) { pending_input = true; return true; }
    return pending_input;
}

static void command(char *s)
{
    char c = s[0];
    char *a = s + 1;
    while (*a == ' ') a++;
    long x = strtol(a, NULL, 10);
    switch (c) {
    case 'r': logging = !logging; break;
    case 'i': gpio_set_level(PIN_INP, x ? 1 : 0); break;
    case 'l': gpio_set_level(PIN_HSL, x ? 1 : 0); break;
    case 'p':                                   // a short pulse is timed with interrupts off, so it is not stretched
        if (x > 0 && x <= 1000) {
            portDISABLE_INTERRUPTS(); gpio_set_level(PIN_HSL, 1); esp_rom_delay_us(x); gpio_set_level(PIN_HSL, 0); portENABLE_INTERRUPTS();
        } else if (x > 0) {
            gpio_set_level(PIN_HSL, 1); esp_rom_delay_us(x); gpio_set_level(PIN_HSL, 0);
        }
        break;
    case 'e': motor_enable((uint8_t)x); break;
    case 's': motor_stop((uint8_t)x); break;
    case 't': { char *sp = strchr(a, ' '); if (sp) motor_torque((uint8_t)x, strtof(sp + 1, NULL)); break; }
    case 'v': motor_read_param((uint8_t)x, 0x701C); break;
    case 'n': { int mv = ntc_mv(); printf("# NTC1 %d mV, %.1f C (rail %.0f mV)\n", mv, ntc_c(mv), V3V3_MV); break; }
    case 'u': if (x > 3000 && x < 3600) V3V3_MV = (float)x; printf("# rail %.0f mV\n", V3V3_MV); break;
    case 'c': sense_report(sense_state()); break;
    case 'k': {
        char *sp = strchr(a, ' ');
        uint32_t sec = x > 0 ? (uint32_t)x : 60, khz = sp ? (uint32_t)strtol(sp + 1, NULL, 10) : 100;
        link_test(sec, khz ? khz : 100);
        break;
    }
    default: break;
    }
}

static void console_poll(void)
{
    char buf[32];
    int n = usb_serial_jtag_read_bytes(buf, sizeof buf, 0);
    if (pending_input) { pending_input = false; line_len = 0; }   // the key that ended a link test is not a command
    for (int i = 0; i < n; i++) {
        if (buf[i] == '\n' || buf[i] == '\r') {
            if (line_len) { line[line_len] = 0; command(line); line_len = 0; }
        } else if (line_len < sizeof line - 1) {
            line[line_len++] = buf[i];
        }
    }
}

// ------------------------------------------------------------------ setup and loop
void app_main(void)
{
    usb_serial_jtag_driver_config_t uc = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&uc));
    usb_serial_jtag_vfs_use_driver();

    gpio_config_t out = {.pin_bit_mask = (1ULL << PIN_HSL) | (1ULL << PIN_INP), .mode = GPIO_MODE_OUTPUT};
    gpio_set_level(PIN_HSL, 0);   // load switch off
    gpio_set_level(PIN_INP, 0);   // hot-swap off
    ESP_ERROR_CHECK(gpio_config(&out));
    gpio_config_t in = {.pin_bit_mask = (1ULL << PIN_CHOP) | (1ULL << PIN_FLT) | (1ULL << PIN_PR_OK) | (1ULL << PIN_MID_OK),
                        .mode = GPIO_MODE_INPUT};   // pull-ups are on the board
    ESP_ERROR_CHECK(gpio_config(&in));
    ntc_setup();

    i2c_master_bus_config_t bc = {
        .i2c_port = -1,
        .sda_io_num = PIN_SDA,
        .scl_io_num = PIN_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
    };
    ESP_ERROR_CHECK(i2c_new_master_bus(&bc, &i2c_bus));
    for (int k = 0; k < 2; k++) {
        ina_dev[k] = add_dev(INA_ADDR[k], INA_KHZ);
        ina_setup(k);
    }
    link_dev = add_dev(INA_LINK, 100);
    printf("# link INA 0x40 %s\n", i2c_master_probe(i2c_bus, INA_LINK, I2C_XFER_MS) == ESP_OK ? "answers (cable fitted)" : "absent (no cable)");
    can_setup();
    printf("# I,t_us,ina,vshunt_uV,i_A,vbus_V,chop_on,hs_flt\n");
    printf("# S,t_us,chop_on,pr_ok,mid_ok,ntc1_mV,ntc1_C\n");

    for (;;) {
        console_poll();
        if (can) can_poll();
        int st = sense_state();
        if (st != last_sense) { sense_report(st); last_sense = st; }
        if (logging) log_inas();
        else vTaskDelay(1);
    }
}

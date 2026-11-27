// Meccanoid Smart Servo chain (Meccano / Spin Master "2015 Smart Protocols"), for Bindi's arms and gestures.
//
// Wiring (one chain, up to 4 modules): servo WHITE = data, RED = 5 V, BLACK = ground.
//   S2 Mini GPIO MECCA_PIN -> 3.3 V side of a BSS138 level shifter -> 5 V side -> WHITE of the first servo.
//   The shifter's pull-ups replace the 22k pull-up Meccano asks for. RED/BLACK from a 5 V supply of 2 A or more,
//   ground shared with the S2 Mini. Never feed the servos from the S2 Mini's own 5 V pin.
//
// Protocol: every frame is 0xFF, one data byte per chain position (1..4), then a checksum whose low nibble names the
// position that must reply. Bytes go out at 417 us per bit: start LOW, 8 bits LSB first, 2 stop bits HIGH. The polled
// module answers with one byte: ~2 ms LOW start bit, then 8 bits as HIGH pulses (> 400 us = 1), LSB first.
// Reserved data bytes: 0xFE = no ID yet, 0xFD = erase ID, 0xFC = report type (servo 0x01, LED 0x02).
// Servo data: 0x18..0xE8 = 0..180 degrees, 0xFA = limp (it then reports its position), 0xF0|rgb = its LED colour.
#pragma once
#include <Arduino.h>

namespace mecca {

static const int PIN = 35;
static const int SLOTS = 4;
static const int BIT_US = 417;
static const uint8_t NO_ID = 0xFE, REPORT_TYPE = 0xFC, LIMP = 0xFA, POS_MIN = 0x18, POS_MAX = 0xE8;
static const uint8_t TYPE_SERVO = 0x01, TYPE_LED = 0x02;
static const int MISSES_TO_DROP = 6;          // replies missed in a row before a module counts as unplugged

struct Slot {
  uint8_t out = NO_ID;      // byte sent to this position every frame
  uint8_t type = 0;         // 0 none, 1 servo, 2 LED
  uint8_t reply = 0;        // last byte it sent back (a servo's position while limp)
  uint8_t colour = 0;       // one-shot LED colour command (0 = none pending)
  uint8_t colourFrames = 0;
  bool limp = true;         // new servos start limp: nothing moves until told to
  int misses = 0;
};

static Slot slot[SLOTS];
static uint8_t polled = 0;
static unsigned long lastFrame = 0;

// The outgoing format is exactly UART 2400 baud 8N2 (417 us bits, LSB first, idle high), so the hardware UART sends it:
// Wi-Fi interrupts can't stretch the bits. The pin is handed back to plain GPIO to read the reply.
static void sendFrame(const uint8_t *bytes, int n) {
  Serial1.begin(2400, SERIAL_8N2, -1, PIN);
  Serial1.write(bytes, n);
  Serial1.flush();
  Serial1.end();
}

// Returns -1 if nothing answered (line held low or no pulses).
static int receiveByte() {
  pinMode(PIN, INPUT);
  delayMicroseconds(1000);
  uint8_t v = 0;
  for (uint8_t m = 0x01; m; m <<= 1) {
    unsigned long w = pulseIn(PIN, HIGH, 2500);
    if (w == 0) return -1;
    if (w > 400) v |= m;
  }
  return v;
}

static uint8_t checksum(const uint8_t d[SLOTS], uint8_t id) {
  int sum = d[0] + d[1] + d[2] + d[3];
  sum = sum + (sum >> 8);
  sum = sum + (sum << 4);
  return (uint8_t)((sum & 0xF0) | id);
}

static uint8_t degToByte(int deg) { return (uint8_t)map(constrain(deg, 0, 180), 0, 180, POS_MIN, POS_MAX); }
static int byteToDeg(uint8_t b) { return map(constrain(b, POS_MIN, POS_MAX), POS_MIN, POS_MAX, 0, 180); }

// One frame and one reply (~30-45 ms).
static void update() {
  uint8_t d[SLOTS];
  for (int i = 0; i < SLOTS; i++) {
    Slot &s = slot[i];
    if (s.type == TYPE_SERVO && s.colourFrames) { d[i] = s.colour; s.colourFrames--; }
    else d[i] = s.out;
  }
  uint8_t frame[6] = {0xFF, d[0], d[1], d[2], d[3], checksum(d, polled)};
  sendFrame(frame, 6);      // ~28 ms
  int r = receiveByte();

  Slot &s = slot[polled];
  if (r < 0 || r == 0x00) {
    if (s.type && ++s.misses >= MISSES_TO_DROP) { s = Slot(); }          // unplugged
    else if (!s.type && s.out == REPORT_TYPE && ++s.misses >= MISSES_TO_DROP) { s = Slot(); }
  } else {
    s.misses = 0;
    if (s.out == NO_ID && r == NO_ID) {
      s.out = REPORT_TYPE;                                               // someone is here: ask what it is
    } else if (s.out == REPORT_TYPE && (r == TYPE_SERVO || r == TYPE_LED)) {
      s.type = r;
      s.out = r == TYPE_SERVO ? LIMP : 0x00;
      s.limp = true;
    } else if (s.type) {
      s.reply = (uint8_t)r;
    }
  }
  polled = (polled + 1) % SLOTS;
  lastFrame = millis();
}

static bool anyModule() {
  for (int i = 0; i < SLOTS; i++) if (slot[i].type || slot[i].out == REPORT_TYPE) return true;
  return false;
}

// Each frame blocks ~30-45 ms, so with nothing plugged in it only looks for servos a couple of times a second.
static void loop() {
  if (millis() - lastFrame >= (anyModule() ? 60UL : 400UL)) update();
}

static bool isServo(int i) { return i >= 0 && i < SLOTS && slot[i].type == TYPE_SERVO; }

static bool move(int i, int deg) {
  if (!isServo(i)) return false;
  slot[i].out = degToByte(deg);
  slot[i].limp = false;
  return true;
}

static bool setLimp(int i, bool on) {
  if (!isServo(i)) return false;
  if (on) slot[i].out = LIMP;
  else slot[i].out = degToByte(byteToDeg(slot[i].reply));                // hold where it was moved to by hand
  slot[i].limp = on;
  return true;
}

static bool setColour(int i, bool r, bool g, bool b) {
  if (!isServo(i)) return false;
  slot[i].colour = 0xF0 | (r ? 1 : 0) | (g ? 2 : 0) | (b ? 4 : 0);
  slot[i].colourFrames = 3 * SLOTS;                                      // a few frames so it surely sees it
  return true;
}

static String stateJson() {
  String j = "{\"pin\":" + String(PIN) + ",\"modules\":[";
  for (int i = 0; i < SLOTS; i++) {
    const Slot &s = slot[i];
    if (i) j += ",";
    if (s.type == TYPE_SERVO) {
      j += "{\"type\":\"servo\",\"limp\":" + String(s.limp ? "true" : "false") + ",\"deg\":" +
           String(s.limp ? byteToDeg(s.reply) : byteToDeg(s.out)) + ",\"reported\":" + String(byteToDeg(s.reply)) + "}";
    } else if (s.type == TYPE_LED) {
      j += "{\"type\":\"led\"}";
    } else {
      j += s.out == REPORT_TYPE ? "{\"type\":\"finding\"}" : "null";
    }
  }
  return j + "]}";
}

static void begin() {
  pinMode(PIN, OUTPUT);
  digitalWrite(PIN, HIGH);
}

}  // namespace mecca

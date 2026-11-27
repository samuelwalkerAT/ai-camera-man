// Pan-tilt for the printer camera, on a LOLIN S2 Mini. Wiring: pan servo signal to GPIO 16, tilt servo signal to
// GPIO 18, servo power from a 5 V supply that shares ground with the board.
//
// First run: join the "CameraPanTilt" Wi-Fi (password in AP_PASSWORD), open http://192.168.4.1 and save your Wi-Fi.
// After that: http://camera-pantilt.local (or the address printed over USB serial).
//   /move?pan=90&tilt=90   /preset?name=bed   /save?name=bed   /state
// Over USB serial, one command per line: move 90 90 | preset bed | save bed | state | wifi-clear
// Bindi's arms: a Meccanoid Smart Servo chain on GPIO 35 (see mecca.h for wiring):
//   /mecca/state   /mecca/servo?id=0&deg=90   /mecca/limp?id=0&on=1   /mecca/colour?id=0&r=1&g=0&b=1
#include <Arduino.h>
#include <ESPmDNS.h>
#include <Preferences.h>
#include <Update.h>
#include <WebServer.h>
#include <WiFi.h>

#include "mecca.h"

static const int PAN_PIN = 16, TILT_PIN = 18;
static const int PAN_CH = 0, TILT_CH = 1;
// Kept short of the servos' stops, and of the arm hitting the yoke or pulling the camera cable.
static const int PAN_MIN = 20, PAN_MAX = 160, TILT_MIN = 30, TILT_MAX = 150;
static const int STEP_MS = 15;              // one degree per step: slow, so the camera doesn't shake
static const unsigned long REST_MS = 800;   // then stop driving the servos, so they don't buzz and heat up
#ifndef AP_PASSWORD_STR
#define AP_PASSWORD_STR "change-me-123"   // setup hotspot password: change it (8+ chars) or set -DAP_PASSWORD_STR=...
#endif
static const char *AP_NAME = "CameraPanTilt", *AP_PASSWORD = AP_PASSWORD_STR;
#ifndef OTA_PASSWORD
#error "Set your wireless-update password: PLATFORMIO_BUILD_FLAGS=-DOTA_PASSWORD=yourpassword"
#endif
#define STR2(x) #x
#define STR(x) STR2(x)
static const char *FIRMWARE_VERSION = "1.3";
#ifndef HUB_SSID
#define HUB_SSID ""      // optional fallback network (e.g. a phone hotspot); empty = off
#define HUB_PASS ""
#endif
static const char *HUB_NAME = HUB_SSID, *HUB_PASSWORD = HUB_PASS;
static const int ROUNDS_BEFORE_OWN_WIFI = 5;
static const unsigned long LOST_WIFI_RESTART_MS = 60000, IDLE_OWN_WIFI_RESTART_MS = 180000;

WebServer server(80);
Preferences prefs;
int panNow = 90, tiltNow = 90;
unsigned long lastMove = 0;
bool driving = false;

// Diffused red LEDs for the Hunter prop's lock-on effect, each through its own resistor. Off at every start.
static const int LIGHTS_PIN = 33;
static bool lightsOn = false;
static void setLights(bool on) {
  lightsOn = on;
  digitalWrite(LIGHTS_PIN, on ? HIGH : LOW);
}

static void writeServo(int channel, int pin, int degrees) {
  ledcAttachPin(pin, channel);
  // 500-2500 us of the 20 ms period, at 14 bits
  ledcWrite(channel, map(degrees, 0, 180, 410, 2048));
  driving = true;
  lastMove = millis();
}

static void stopDriving() {
  ledcDetachPin(PAN_PIN);
  ledcDetachPin(TILT_PIN);
  driving = false;
}

static void glide(int channel, int pin, int &now, int target) {
  writeServo(channel, pin, now);
  while (now != target) {
    now += target > now ? 1 : -1;
    writeServo(channel, pin, now);
    delay(STEP_MS);
    server.handleClient();
  }
}

// One servo at a time, so the two never pull their start-up current together.
static void moveTo(int pan, int tilt) {
  glide(PAN_CH, PAN_PIN, panNow, constrain(pan, PAN_MIN, PAN_MAX));
  glide(TILT_CH, TILT_PIN, tiltNow, constrain(tilt, TILT_MIN, TILT_MAX));
  prefs.putInt("pan", panNow);
  prefs.putInt("tilt", tiltNow);
}

static bool validName(const String &name) {
  if (name.isEmpty() || name.length() > 8) return false;
  for (char c : name) if (!isalnum(c)) return false;
  return true;
}

static bool savePreset(const String &name) {
  if (!validName(name)) return false;
  prefs.putInt(("p" + name).c_str(), panNow);
  prefs.putInt(("t" + name).c_str(), tiltNow);
  return true;
}

static bool goToPreset(const String &name) {
  if (!validName(name) || !prefs.isKey(("p" + name).c_str())) return false;
  moveTo(prefs.getInt(("p" + name).c_str()), prefs.getInt(("t" + name).c_str()));
  return true;
}

static String stateJson() {
  return "{\"version\":\"" + String(FIRMWARE_VERSION) + "\",\"pan\":" + String(panNow) + ",\"tilt\":" + String(tiltNow) + ",\"panMin\":" + PAN_MIN + ",\"panMax\":" + PAN_MAX +
         ",\"tiltMin\":" + TILT_MIN + ",\"tiltMax\":" + TILT_MAX + ",\"wifi\":\"" +
         (WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : String("not connected")) + "\"}";
}

static const char PAGE[] PROGMEM = R"html(<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>Camera pan-tilt</title><style>body{font:16px sans-serif;max-width:26em;margin:1em auto;padding:0 1em}
input[type=range]{width:100%}button{padding:.6em 1em;margin:.2em}</style><h2>Camera pan-tilt</h2>
Pan <b id=pv></b><input id=pan type=range><br>Tilt <b id=tv></b><input id=tilt type=range><p>
<button onclick="fetch('/preset?name=bed').then(load)">Full bed</button>
<button onclick="fetch('/preset?name=nozzle').then(load)">Nozzle</button><p>
<button onclick="fetch('/save?name=bed')">Save as Full bed</button>
<button onclick="fetch('/save?name=nozzle')">Save as Nozzle</button>
<h3>Wi-Fi</h3><form method=post action=/wifi><input name=ssid placeholder="Network"> <input name=pass type=password placeholder="Password">
<button>Save and restart</button></form><p id=w></p><script>
function go(){fetch('/move?pan='+pan.value+'&tilt='+tilt.value).then(load)}
function load(){fetch('/state').then(r=>r.json()).then(s=>{pan.min=s.panMin;pan.max=s.panMax;pan.value=s.pan;pv.textContent=s.pan;
tilt.min=s.tiltMin;tilt.max=s.tiltMax;tilt.value=s.tilt;tv.textContent=s.tilt;w.textContent='Connected: '+s.wifi})}
pan.onchange=go;tilt.onchange=go;load()</script>)html";

static void setupWeb() {
  server.on("/", [] { server.send_P(200, "text/html", PAGE); });
  server.on("/state", [] { server.send(200, "application/json", stateJson()); });
  server.on("/move", [] {
    if (!server.hasArg("pan") || !server.hasArg("tilt")) return server.send(400, "text/plain", "pan and tilt are required");
    moveTo(server.arg("pan").toInt(), server.arg("tilt").toInt());
    server.send(200, "application/json", stateJson());
  });
  server.on("/lights", [] {
    setLights(server.arg("on") == "1");
    server.send(200, "application/json", stateJson());
  });
  server.on("/preset", [] {
    if (!goToPreset(server.arg("name"))) return server.send(404, "text/plain", "no such preset");
    server.send(200, "application/json", stateJson());
  });
  server.on("/save", [] {
    if (!savePreset(server.arg("name"))) return server.send(400, "text/plain", "bad preset name");
    server.send(200, "application/json", stateJson());
  });
  server.on("/wifi", HTTP_POST, [] {
    prefs.putString("ssid", server.arg("ssid"));
    prefs.putString("pass", server.arg("pass"));
    server.send(200, "text/plain", "Saved. Restarting: open http://camera-pantilt.local on your Wi-Fi.");
    delay(500);
    ESP.restart();
  });
  server.on("/mecca/state", [] { server.send(200, "application/json", mecca::stateJson()); });
  server.on("/mecca/servo", [] {
    if (!mecca::move(server.arg("id").toInt(), server.arg("deg").toInt())) return server.send(404, "text/plain", "no servo there");
    server.send(200, "application/json", mecca::stateJson());
  });
  server.on("/mecca/limp", [] {
    if (!mecca::setLimp(server.arg("id").toInt(), server.arg("on") != "0")) return server.send(404, "text/plain", "no servo there");
    server.send(200, "application/json", mecca::stateJson());
  });
  server.on("/mecca/colour", [] {
    if (!mecca::setColour(server.arg("id").toInt(), server.arg("r") == "1", server.arg("g") == "1", server.arg("b") == "1"))
      return server.send(404, "text/plain", "no servo there");
    server.send(200, "application/json", mecca::stateJson());
  });
  // Wireless firmware update: POST /update, multipart "firmware" file, password in X-Update-Password.
  static const char *updateHeaders[] = {"X-Update-Password"};
  server.collectHeaders(updateHeaders, 1);
  server.on("/update", HTTP_POST, [] {
    if (server.header("X-Update-Password") != STR(OTA_PASSWORD)) return server.send(403, "text/plain", "Wrong password");
    if (Update.hasError()) return server.send(500, "text/plain", Update.errorString());
    server.send(200, "text/plain", "Updated. Restarting.");
    delay(500);
    ESP.restart();
  }, [] {
    if (server.header("X-Update-Password") != STR(OTA_PASSWORD)) return;
    HTTPUpload &upload = server.upload();
    if (upload.status == UPLOAD_FILE_START) {
      stopDriving();
      Update.begin(UPDATE_SIZE_UNKNOWN);
    } else if (upload.status == UPLOAD_FILE_WRITE) {
      Update.write(upload.buf, upload.currentSize);
    } else if (upload.status == UPLOAD_FILE_END) {
      Update.end(true);
    } else if (upload.status == UPLOAD_FILE_ABORTED) {
      Update.abort();   // the running firmware stays in place
    }
  });
  server.begin();
}

static bool tryJoin(const String &ssid, const String &pass, int seconds) {
  WiFi.disconnect();
  WiFi.begin(ssid.c_str(), pass.c_str());
  for (int i = 0; i < seconds * 4 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  return WiFi.status() == WL_CONNECTED;
}

static void setupWifi() {
  String ssid = prefs.getString("ssid", ""), pass = prefs.getString("pass", "");
  WiFi.mode(WIFI_STA);
  // Its saved network first, then the Hunter camera's own Wi-Fi, which appears about 20 seconds after the camera starts
  // if it can't find a network either. So no Wi-Fi anywhere still leaves the two boards connected.
  for (int round = 0; round < ROUNDS_BEFORE_OWN_WIFI && WiFi.status() != WL_CONNECTED; round++) {
    if (!ssid.isEmpty() && tryJoin(ssid, pass, 12)) break;
    if (HUB_NAME[0]) tryJoin(HUB_NAME, HUB_PASSWORD, 10);
  }
  if (WiFi.status() == WL_CONNECTED) {
    MDNS.begin("camera-pantilt");
    MDNS.addService("http", "tcp", 80);
  } else {
    WiFi.mode(WIFI_AP);
    WiFi.softAP(AP_NAME, AP_PASSWORD);
  }
}

static void serialCommand(String line) {
  line.trim();
  int a, b;
  if (sscanf(line.c_str(), "move %d %d", &a, &b) == 2) {
    moveTo(a, b);
  } else if (line.startsWith("preset ")) {
    if (!goToPreset(line.substring(7))) Serial.println("no such preset");
  } else if (line.startsWith("save ")) {
    if (!savePreset(line.substring(5))) Serial.println("bad preset name");
  } else if (line == "wifi-clear") {
    prefs.remove("ssid");
    prefs.remove("pass");
    Serial.println("Wi-Fi cleared, restarting");
    delay(200);
    ESP.restart();
  } else if (line != "state") {
    Serial.println("commands: move <pan> <tilt> | preset <name> | save <name> | state | wifi-clear");
    return;
  }
  Serial.println(stateJson());
}

void setup() {
  Serial.begin(115200);
  pinMode(LIGHTS_PIN, OUTPUT);
  setLights(false);
  prefs.begin("pantilt");
  panNow = constrain(prefs.getInt("pan", 90), PAN_MIN, PAN_MAX);
  tiltNow = constrain(prefs.getInt("tilt", 90), TILT_MIN, TILT_MAX);
  ledcSetup(PAN_CH, 50, 14);
  ledcSetup(TILT_CH, 50, 14);
  mecca::begin();
  setupWifi();
  setupWeb();
}

void loop() {
  server.handleClient();
  mecca::loop();
  if (driving && millis() - lastMove > REST_MS) stopDriving();
  if (Serial.available()) serialCommand(Serial.readStringUntil('\n'));
  // Never strand itself: lost its network, or sitting on its own Wi-Fi with nobody on it, so go and look again.
  static unsigned long lastGood = millis();
  bool onNetwork = WiFi.getMode() == WIFI_STA && WiFi.status() == WL_CONNECTED;
  bool ownWifiInUse = WiFi.getMode() == WIFI_AP && WiFi.softAPgetStationNum() > 0;
  if (onNetwork || ownWifiInUse || driving) lastGood = millis();
  else if (millis() - lastGood > (WiFi.getMode() == WIFI_AP ? IDLE_OWN_WIFI_RESTART_MS : LOST_WIFI_RESTART_MS)) ESP.restart();
}

// ESP32 + PZEM-004T v3 power sensor for one game console.
// Sends the console's power draw (W) to the Game Zone Monitor API every minute.
//
// Wiring: PZEM TX -> ESP32 GPIO16 (RX2), PZEM RX -> GPIO17 (TX2), 5V, GND.
// The PZEM current coil goes on the console's power line (installed by an electrician).
// Libraries: PZEM004Tv30 (mandulaj), WiFi, HTTPClient.

#include <WiFi.h>
#include <HTTPClient.h>
#include <PZEM004Tv30.h>

const char* WIFI_SSID   = "YOUR_WIFI";
const char* WIFI_PASS   = "YOUR_PASSWORD";
// FastAPI server:      http://<server>:8000/api/readings
// WordPress plugin:    https://<your-site>/wp-json/gamezone/v1/readings
const char* API_URL     = "http://192.0.2.10:8000/api/readings";
const char* DEVICE_KEY  = "change-me";                              // same as DEVICE_KEY on server
const char* CONSOLE_ID  = "PS5-1";
const unsigned long INTERVAL_MS = 60UL * 1000UL;

PZEM004Tv30 pzem(Serial2, 16, 17);
unsigned long lastSend = 0;

void connectWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
}

void setup() {
  Serial.begin(115200);
  connectWifi();
}

void loop() {
  if (millis() - lastSend < INTERVAL_MS) return;
  lastSend = millis();

  float watts = pzem.power();
  if (isnan(watts)) watts = -1;          // sensor read error -> server shows it

  connectWifi();
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  http.begin(API_URL);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Key", DEVICE_KEY);   // used by the WordPress plugin
  String body = String("{\"console\":\"") + CONSOLE_ID + "\",\"watts\":" + String(watts, 1) +
                ",\"key\":\"" + DEVICE_KEY + "\"}";
  int code = http.POST(body);
  Serial.printf("sent %.1f W -> HTTP %d\n", watts, code);
  http.end();
}

// =====================================================
// Nano ESP32 + MPU9250 + Buzzer Anti-Theft Alarm
// WiFi Version — TCP socket replaces USB serial
// Peace Sign Disarm + Silent Auto Rearm After 30 Seconds
// =====================================================
//
// Setup:
// 1. Create a secrets.h file next to this sketch with:
//      #define WIFI_SSID     "your_network_name"
//      #define WIFI_PASSWORD "your_password"
//    secrets.h is in .gitignore and must never be committed.
//
// 2. Flash this sketch to the ESP32.
//
// 3. Open Serial Monitor at 115200 baud.
//    The ESP32 will print its IP address on boot.
//    Copy that IP into config.py as ESP32_WIFI_HOST.
//
// 4. Set USE_WIFI = True in config.py and run main.py.
//
// Wiring:
// MPU9250 VCC -> Nano ESP32 3.3V
// MPU9250 GND -> Nano ESP32 GND
// MPU9250 SDA -> Nano ESP32 A4 / SDA
// MPU9250 SCL -> Nano ESP32 A5 / SCL
// Buzzer  +   -> Nano ESP32 D6
// Buzzer  -   -> Nano ESP32 GND
//
// Commands (sent from Python via TCP):
// ARM    -> arm system and recalibrate baseline
// DISARM -> stop buzzer and disarm system
// RESET  -> stop buzzer, keep armed, recalibrate baseline
//
// Commands also work via Serial Monitor for debugging.

#include <Wire.h>
#include <MPU9250_asukiaaa.h>
#include <WiFi.h>
#include "secrets.h"

#define BUZZER_PIN         D6
#define TCP_PORT           8888

#define MOTION_THRESHOLD   0.40
#define SAMPLE_DELAY_MS    100
#define STATUS_PRINT_MS    500
#define BUZZER_FREQUENCY   2000
#define AUTO_REARM_DELAY   30000

MPU9250_asukiaaa mpu;
WiFiServer server(TCP_PORT);
WiFiClient client;

float baseAx = 0, baseAy = 0, baseAz = 0;
float ax = 0, ay = 0, az = 0;

bool alarmArmed      = true;
bool alarmTriggered  = false;
bool disarmedByPeace = false;

unsigned long disarmTime      = 0;
unsigned long lastStatusPrint = 0;

String inBuffer = "";

// =====================================================
// Setup
// =====================================================

void setup() {
  Serial.begin(115200);
  delay(500);

  pinMode(BUZZER_PIN, OUTPUT);
  noTone(BUZZER_PIN);

  Wire.begin();
  mpu.setWire(&Wire);
  mpu.beginAccel();

  // Connect to WiFi
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi");
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(500);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\nWiFi connection failed. Rebooting...");
    delay(3000);
    ESP.restart();
  }

  Serial.println();
  Serial.print("WiFi connected. IP: ");
  Serial.println(WiFi.localIP());
  Serial.print("TCP server listening on port ");
  Serial.println(TCP_PORT);
  Serial.println("Copy the IP above into config.py as ESP32_WIFI_HOST");

  server.begin();

  Serial.println("Calibrating baseline — keep device still...");
  delay(1000);
  calibrateBaseline();

  alarmArmed      = true;
  alarmTriggered  = false;
  disarmedByPeace = false;
  disarmTime      = 0;

  noTone(BUZZER_PIN);

  sendLine("STATUS: ARMED");
  Serial.println("Commands: ARM, DISARM, RESET");
}

// =====================================================
// Main loop
// =====================================================

void loop() {
  // Accept a new client if the previous one disconnected
  if (!client || !client.connected()) {
    WiFiClient newClient = server.accept();
    if (newClient) {
      client = newClient;
      Serial.println("Python client connected.");
    }
  }

  readCommands();
  handleAutoRearm();

  // Read accelerometer
  mpu.accelUpdate();
  ax = mpu.accelX();
  ay = mpu.accelY();
  az = mpu.accelZ();

  float movement = calculateMovement();

  if (alarmArmed && !disarmedByPeace && movement > MOTION_THRESHOLD) {
    alarmTriggered = true;
  }

  if (alarmTriggered && alarmArmed && !disarmedByPeace) {
    tone(BUZZER_PIN, BUZZER_FREQUENCY);
  } else {
    noTone(BUZZER_PIN);
  }

  printTelemetry(movement);

  delay(SAMPLE_DELAY_MS);
}

// =====================================================
// Send a line to both Serial and WiFi client
// =====================================================

void sendLine(String msg) {
  Serial.println(msg);
  if (client && client.connected()) {
    client.println(msg);
  }
}

// =====================================================
// Read commands from WiFi client and Serial (for debug)
// =====================================================

void readCommands() {
  // WiFi client
  while (client && client.available()) {
    char c = client.read();
    if (c == '\n') {
      inBuffer.trim();
      inBuffer.toUpperCase();
      if (inBuffer.length() > 0) {
        handleCommand(inBuffer);
      }
      inBuffer = "";
    } else if (c != '\r') {
      inBuffer += c;
    }
  }

  // Serial (useful for testing without Python)
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      inBuffer.trim();
      inBuffer.toUpperCase();
      if (inBuffer.length() > 0) {
        handleCommand(inBuffer);
      }
      inBuffer = "";
    } else if (c != '\r') {
      inBuffer += c;
    }
  }
}

// =====================================================
// Handle a received command string
// =====================================================

void handleCommand(String cmd) {
  if (cmd == "ARM") {
    sendLine("COMMAND_RECEIVED: ARM");
    sendLine("STATUS: ARMING");
    sendLine("Keep the device still for recalibration...");

    noTone(BUZZER_PIN);
    alarmArmed      = false;
    alarmTriggered  = false;
    disarmedByPeace = false;
    disarmTime      = 0;

    calibrateBaseline();

    alarmArmed      = true;
    alarmTriggered  = false;
    disarmedByPeace = false;
    disarmTime      = 0;

    noTone(BUZZER_PIN);
    sendLine("STATUS: ARMED");

  } else if (cmd == "DISARM") {
    sendLine("COMMAND_RECEIVED: DISARM");

    alarmArmed      = false;
    alarmTriggered  = false;
    disarmedByPeace = true;
    disarmTime      = millis();

    noTone(BUZZER_PIN);

    sendLine("STATUS: DISARMED_BY_PEACE_SIGN");
    sendLine("STATUS: AUTO_REARM_TIMER_STARTED_30_SECONDS");

  } else if (cmd == "RESET") {
    sendLine("COMMAND_RECEIVED: RESET");
    sendLine("STATUS: RESETTING");
    sendLine("Keep the device still for recalibration...");

    noTone(BUZZER_PIN);
    alarmArmed      = false;
    alarmTriggered  = false;
    disarmedByPeace = false;
    disarmTime      = 0;

    calibrateBaseline();

    alarmArmed      = true;
    alarmTriggered  = false;
    disarmedByPeace = false;
    disarmTime      = 0;

    noTone(BUZZER_PIN);

    sendLine("STATUS: RESET_COMPLETE_ARMED");
    sendLine("STATUS: ARMED");

  } else {
    sendLine("COMMAND_RECEIVED: " + cmd);
    sendLine("STATUS: UNKNOWN_COMMAND " + cmd);
  }
}

// =====================================================
// Auto re-arm 30 seconds after disarm
// =====================================================

void handleAutoRearm() {
  if (!alarmArmed && disarmedByPeace && disarmTime > 0) {
    unsigned long elapsed = millis() - disarmTime;

    if (elapsed >= AUTO_REARM_DELAY) {
      sendLine("STATUS: AUTO_REARMING_AFTER_30_SECONDS");
      sendLine("STATUS: AUTO_RECALIBRATING_BASELINE");

      noTone(BUZZER_PIN);
      alarmArmed      = false;
      alarmTriggered  = false;
      disarmedByPeace = false;

      calibrateBaseline();

      alarmArmed      = true;
      alarmTriggered  = false;
      disarmedByPeace = false;
      disarmTime      = 0;

      noTone(BUZZER_PIN);
      sendLine("STATUS: ARMED");
    }
  }
}

// =====================================================
// Calibrate accelerometer baseline (100 samples)
// =====================================================

void calibrateBaseline() {
  float sx = 0, sy = 0, sz = 0;
  const int samples = 100;

  for (int i = 0; i < samples; i++) {
    mpu.accelUpdate();
    sx += mpu.accelX();
    sy += mpu.accelY();
    sz += mpu.accelZ();
    delay(10);
  }

  baseAx = sx / samples;
  baseAy = sy / samples;
  baseAz = sz / samples;

  String msg = "TELEMETRY | BASELINE AX: " + String(baseAx) +
               " AY: " + String(baseAy) +
               " AZ: " + String(baseAz);
  sendLine(msg);
  sendLine("STATUS: CALIBRATION_COMPLETE");
}

// =====================================================
// Calculate 3D movement from baseline
// =====================================================

float calculateMovement() {
  float dx = ax - baseAx;
  float dy = ay - baseAy;
  float dz = az - baseAz;
  return sqrt(dx * dx + dy * dy + dz * dz);
}

// =====================================================
// Print telemetry (prefixed so Python can skip cheaply)
// =====================================================

void printTelemetry(float movement) {
  if (millis() - lastStatusPrint >= STATUS_PRINT_MS) {
    lastStatusPrint = millis();

    String msg = "TELEMETRY | AX: " + String(ax) +
                 " AY: " + String(ay) +
                 " AZ: " + String(az) +
                 " | MOVEMENT: " + String(movement) +
                 " | THRESHOLD: " + String(MOTION_THRESHOLD) +
                 " | ARMED: " + (alarmArmed ? "YES" : "NO") +
                 " | ALARM: " + (alarmTriggered ? "YES" : "NO");

    if (!alarmArmed && disarmedByPeace && disarmTime > 0) {
      unsigned long elapsed = millis() - disarmTime;
      unsigned long remaining = 0;
      if (elapsed < AUTO_REARM_DELAY) {
        remaining = (AUTO_REARM_DELAY - elapsed) / 1000;
      }
      msg += " | REARM_IN: " + String(remaining) + "s";
    }

    sendLine(msg);
  }
}

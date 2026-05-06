// =====================================================
// Nano ESP32 + MPU9250 + Buzzer Anti-Theft Alarm
// Access Point + Serial Combined Version
// Peace Sign Disarm + Auto Rearm After 30 Seconds
// =====================================================

#include <Wire.h>
#include <MPU9250_asukiaaa.h>
#include <WiFi.h>

// =====================================================
// Access Point credentials
// =====================================================

const char* AP_SSID     = "Anti_Theft_ESP32";
const char* AP_PASSWORD = "antitheft123";

// ESP32 IP is always 192.168.4.1 — no need to look it up

// =====================================================
// Settings
// =====================================================

#define BUZZER_PIN             D6
#define TCP_PORT               8888

#define MOTION_THRESHOLD       0.40
#define SAMPLE_DELAY_MS        100
#define STATUS_PRINT_DELAY_MS  500
#define BUZZER_FREQUENCY       2000
#define AUTO_REARM_DELAY_MS    30000

// =====================================================
// Globals
// =====================================================

MPU9250_asukiaaa mpu;

WiFiServer server(TCP_PORT);
WiFiClient client;

bool wifiConnected = false;

float baseAx = 0, baseAy = 0, baseAz = 0;
float ax = 0, ay = 0, az = 0;

bool alarmArmed          = true;
bool alarmTriggered      = false;
bool disarmedByPeaceSign = false;

unsigned long lastStatusPrint = 0;
unsigned long disarmTime      = 0;

String inBuffer = "";

// =====================================================
// Setup
// =====================================================

void setup() {
  Serial.begin(115200);
  delay(500);

  pinMode(BUZZER_PIN, OUTPUT);
  stopBuzzer();

  Wire.begin();
  mpu.setWire(&Wire);
  mpu.beginAccel();

  sendLine("============================================");
  sendLine("NANO ESP32 ANTI-THEFT SYSTEM STARTING");
  sendLine("ACCESS POINT + SERIAL COMBINED MODE");
  sendLine("============================================");

  connectWiFi();

  sendLine("Keep the device completely still.");
  sendLine("Calibrating baseline...");
  delay(1000);
  calibrateBaseline();

  alarmArmed          = true;
  alarmTriggered      = false;
  disarmedByPeaceSign = false;
  disarmTime          = 0;

  stopBuzzer();

  sendLine("STATUS: CALIBRATION_COMPLETE");
  sendLine("STATUS: ARMED");
  sendLine("Commands: ARM, DISARM, RESET");
}

// =====================================================
// Main loop
// =====================================================

void loop() {
  if (wifiConnected && (!client || !client.connected())) {
    WiFiClient newClient = server.accept();
    if (newClient) {
      client = newClient;
      Serial.println("Python WiFi client connected.");
    }
  }

  readCommands();
  handleAutoRearm();

  readMPU();
  float movementAmount = calculateMovement();

  if (alarmArmed && !disarmedByPeaceSign && movementAmount > MOTION_THRESHOLD) {
    alarmTriggered = true;
  }

  if (alarmTriggered && alarmArmed && !disarmedByPeaceSign) {
    startBuzzer();
  } else {
    stopBuzzer();
  }

  printStatus(movementAmount);

  delay(SAMPLE_DELAY_MS);
}

// =====================================================
// Access Point setup
// =====================================================

void connectWiFi() {
  WiFi.softAP(AP_SSID, AP_PASSWORD);

  Serial.println("Access Point started.");
  Serial.print("Network name: ");
  Serial.println(AP_SSID);
  Serial.print("Password: ");
  Serial.println(AP_PASSWORD);
  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.softAPIP());
  Serial.println("Connect your laptop to this network.");
  Serial.println("Set ESP32_WIFI_HOST = \"192.168.4.1\" in config.py");

  server.begin();
  wifiConnected = true;
}

// =====================================================
// Send a line to Serial AND WiFi client
// =====================================================

void sendLine(String msg) {
  Serial.println(msg);
  if (wifiConnected && client && client.connected()) {
    client.println(msg);
  }
}

// =====================================================
// Read commands from Serial and WiFi
// =====================================================

void readCommands() {
  while (Serial.available() > 0) {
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

  if (wifiConnected && client && client.connected()) {
    while (client.available()) {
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
  }
}

// =====================================================
// Handle a command string
// =====================================================

void handleCommand(String command) {
  if (command == "ARM") {
    sendLine("COMMAND_RECEIVED: ARM");
    forceArmAndRecalibrate();

  } else if (command == "DISARM") {
    sendLine("COMMAND_RECEIVED: DISARM");
    forceDisarm();
    sendLine("STATUS: DISARMED_BY_PEACE_SIGN");
    sendLine("STATUS: AUTO_REARM_TIMER_STARTED_30_SECONDS");

  } else if (command == "RESET") {
    sendLine("COMMAND_RECEIVED: RESET");
    forceResetAndRecalibrate();

  } else {
    sendLine("COMMAND_RECEIVED: " + command);
    sendLine("STATUS: UNKNOWN_COMMAND " + command);
  }
}

// =====================================================
// Alarm control
// =====================================================

void startBuzzer() {
  tone(BUZZER_PIN, BUZZER_FREQUENCY);
}

void stopBuzzer() {
  noTone(BUZZER_PIN);
  digitalWrite(BUZZER_PIN, LOW);
}

void forceDisarm() {
  alarmArmed          = false;
  alarmTriggered      = false;
  disarmedByPeaceSign = true;
  disarmTime          = millis();
  stopBuzzer();
}

void forceArmAndRecalibrate() {
  stopBuzzer();
  alarmArmed          = false;
  alarmTriggered      = false;
  disarmedByPeaceSign = false;
  disarmTime          = 0;

  sendLine("STATUS: ARMING");
  sendLine("Keep the device still for recalibration...");
  calibrateBaseline();

  alarmArmed          = true;
  alarmTriggered      = false;
  disarmedByPeaceSign = false;
  disarmTime          = 0;
  stopBuzzer();

  sendLine("STATUS: ARMED");
}

void forceResetAndRecalibrate() {
  stopBuzzer();
  alarmArmed          = false;
  alarmTriggered      = false;
  disarmedByPeaceSign = false;
  disarmTime          = 0;

  sendLine("STATUS: RESETTING");
  sendLine("Keep the device still for recalibration...");
  calibrateBaseline();

  alarmArmed          = true;
  alarmTriggered      = false;
  disarmedByPeaceSign = false;
  disarmTime          = 0;
  stopBuzzer();

  sendLine("STATUS: RESET_COMPLETE_ARMED");
  sendLine("STATUS: ARMED");
}

// =====================================================
// Auto re-arm after 30 seconds
// =====================================================

void handleAutoRearm() {
  if (!alarmArmed && disarmedByPeaceSign && disarmTime > 0) {
    unsigned long elapsed = millis() - disarmTime;

    if (elapsed >= AUTO_REARM_DELAY_MS) {
      sendLine("STATUS: AUTO_REARMING_AFTER_30_SECONDS");
      sendLine("STATUS: AUTO_RECALIBRATING_BASELINE");

      stopBuzzer();
      alarmArmed          = false;
      alarmTriggered      = false;
      disarmedByPeaceSign = false;

      calibrateBaseline();

      alarmArmed          = true;
      alarmTriggered      = false;
      disarmedByPeaceSign = false;
      disarmTime          = 0;
      stopBuzzer();

      sendLine("STATUS: ARMED");
    }
  }
}

// =====================================================
// MPU9250
// =====================================================

void readMPU() {
  mpu.accelUpdate();
  ax = mpu.accelX();
  ay = mpu.accelY();
  az = mpu.accelZ();
}

float calculateMovement() {
  float dx = ax - baseAx;
  float dy = ay - baseAy;
  float dz = az - baseAz;
  return sqrt(dx * dx + dy * dy + dz * dz);
}

void calibrateBaseline() {
  float sumAx = 0, sumAy = 0, sumAz = 0;
  const int samples = 100;

  for (int i = 0; i < samples; i++) {
    readMPU();
    sumAx += ax;
    sumAy += ay;
    sumAz += az;
    delay(10);
  }

  baseAx = sumAx / samples;
  baseAy = sumAy / samples;
  baseAz = sumAz / samples;

  String msg = "TELEMETRY | BASELINE AX: " + String(baseAx) +
               " AY: " + String(baseAy) +
               " AZ: " + String(baseAz);
  sendLine(msg);
  sendLine("STATUS: CALIBRATION_COMPLETE");
}

// =====================================================
// Telemetry
// =====================================================

void printStatus(float movementAmount) {
  if (millis() - lastStatusPrint >= STATUS_PRINT_DELAY_MS) {
    lastStatusPrint = millis();

    String msg = "TELEMETRY | AX: " + String(ax) +
                 " | AY: " + String(ay) +
                 " | AZ: " + String(az) +
                 " | MOVEMENT: " + String(movementAmount) +
                 " | THRESHOLD: " + String(MOTION_THRESHOLD) +
                 " | ARMED: " + (alarmArmed ? "YES" : "NO") +
                 " | DISARMED: " + (disarmedByPeaceSign ? "YES" : "NO") +
                 " | ALARM: " + (alarmTriggered ? "YES" : "NO") +
                 " | WIFI: " + (wifiConnected ? "YES" : "NO");

    if (!alarmArmed && disarmedByPeaceSign && disarmTime > 0) {
      unsigned long elapsed = millis() - disarmTime;
      unsigned long remaining = 0;
      if (elapsed < AUTO_REARM_DELAY_MS) {
        remaining = (AUTO_REARM_DELAY_MS - elapsed) / 1000;
      }
      msg += " | REARM_IN: " + String(remaining) + "s";
    }

    sendLine(msg);
  }
}
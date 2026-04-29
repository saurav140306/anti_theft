#include <Wire.h>
#include <MPU9250_asukiaaa.h>

// =====================================================
// Nano ESP32 + MPU9250 + Buzzer Anti-Theft Alarm
// Integrated with Python Peace Sign Detection
// =====================================================
//
// Wiring:
// MPU9250 VCC -> Nano ESP32 3.3V
// MPU9250 GND -> Nano ESP32 GND
// MPU9250 SDA -> Nano ESP32 A4 / SDA
// MPU9250 SCL -> Nano ESP32 A5 / SCL
//
// Buzzer + -> Nano ESP32 D6
// Buzzer - -> Nano ESP32 GND
//
// Serial commands from Python:
// ARM    -> arm system and recalibrate baseline
// DISARM -> stop buzzer and disarm system
// RESET  -> stop buzzer, keep armed, and recalibrate baseline

#define BUZZER_PIN 6

#define MOTION_THRESHOLD 0.40
#define SAMPLE_DELAY_MS 100
#define STATUS_PRINT_DELAY_MS 500
#define BUZZER_FREQUENCY 2000

MPU9250_asukiaaa mpu;

float baseAx = 0;
float baseAy = 0;
float baseAz = 0;

float ax = 0;
float ay = 0;
float az = 0;

bool alarmArmed = true;
bool alarmTriggered = false;
bool disarmedByPeaceSign = false;

unsigned long lastStatusPrint = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(BUZZER_PIN, OUTPUT);
  noTone(BUZZER_PIN);
  digitalWrite(BUZZER_PIN, LOW);

  Wire.begin();

  mpu.setWire(&Wire);
  mpu.beginAccel();

  Serial.println("============================================");
  Serial.println("NANO ESP32 ANTI-THEFT SYSTEM STARTING");
  Serial.println("SYSTEM WILL START ARMED");
  Serial.println("============================================");

  Serial.println("Keep the device completely still.");
  Serial.println("Calibrating baseline...");

  delay(1000);
  calibrateBaseline();

  alarmArmed = true;
  alarmTriggered = false;
  disarmedByPeaceSign = false;

  Serial.println("Calibration complete.");
  Serial.println("STATUS: ARMED");
  Serial.println("Commands: ARM, DISARM, RESET");
}

void loop() {
  readSerialCommands();

  readMPU();

  float movementAmount = calculateMovement();

  if (alarmArmed && !disarmedByPeaceSign) {
    if (movementAmount > MOTION_THRESHOLD) {
      alarmTriggered = true;
    }
  }

  if (alarmTriggered && alarmArmed && !disarmedByPeaceSign) {
    tone(BUZZER_PIN, BUZZER_FREQUENCY);
  } else {
    noTone(BUZZER_PIN);
    digitalWrite(BUZZER_PIN, LOW);
  }

  printStatus(movementAmount);

  delay(SAMPLE_DELAY_MS);
}

void readSerialCommands() {
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();
    command.toUpperCase();

    if (command == "ARM") {
      disarmedByPeaceSign = false;
      alarmArmed = true;
      alarmTriggered = false;

      noTone(BUZZER_PIN);
      digitalWrite(BUZZER_PIN, LOW);

      Serial.println("STATUS: ARMING");
      Serial.println("Keep the device still for recalibration...");
      calibrateBaseline();
      Serial.println("STATUS: ARMED");
    }

    else if (command == "DISARM") {
      alarmArmed = false;
      alarmTriggered = false;
      disarmedByPeaceSign = true;

      noTone(BUZZER_PIN);
      digitalWrite(BUZZER_PIN, LOW);

      Serial.println("STATUS: DISARMED_BY_PEACE_SIGN");
    }

    else if (command == "RESET") {
      disarmedByPeaceSign = false;
      alarmArmed = true;
      alarmTriggered = false;

      noTone(BUZZER_PIN);
      digitalWrite(BUZZER_PIN, LOW);

      Serial.println("STATUS: RESETTING");
      Serial.println("Keep the device still for recalibration...");
      calibrateBaseline();
      Serial.println("STATUS: RESET_COMPLETE_ARMED");
      Serial.println("STATUS: ARMED");
    }

    else {
      Serial.print("STATUS: UNKNOWN_COMMAND ");
      Serial.println(command);
    }
  }
}

void calibrateBaseline() {
  float sumAx = 0;
  float sumAy = 0;
  float sumAz = 0;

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

  Serial.print("BASELINE AX: ");
  Serial.print(baseAx);
  Serial.print(" | AY: ");
  Serial.print(baseAy);
  Serial.print(" | AZ: ");
  Serial.println(baseAz);
}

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

void printStatus(float movementAmount) {
  if (millis() - lastStatusPrint >= STATUS_PRINT_DELAY_MS) {
    lastStatusPrint = millis();

    Serial.print("AX: ");
    Serial.print(ax);
    Serial.print(" | AY: ");
    Serial.print(ay);
    Serial.print(" | AZ: ");
    Serial.print(az);

    Serial.print(" | MOVEMENT: ");
    Serial.print(movementAmount);

    Serial.print(" | THRESHOLD: ");
    Serial.print(MOTION_THRESHOLD);

    Serial.print(" | ARMED: ");
    Serial.print(alarmArmed ? "YES" : "NO");

    Serial.print(" | DISARMED: ");
    Serial.print(disarmedByPeaceSign ? "YES" : "NO");

    Serial.print(" | ALARM: ");
    Serial.println(alarmTriggered ? "YES" : "NO");
  }
}
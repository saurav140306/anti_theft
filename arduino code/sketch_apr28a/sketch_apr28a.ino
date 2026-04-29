#define BUZZER_PIN D6

void setup() {
  pinMode(BUZZER_PIN, OUTPUT);
}

void loop() {
  tone(BUZZER_PIN, 2000);
  delay(500);

  noTone(BUZZER_PIN);
  delay(500);
}
#include <Adafruit_NeoPixel.h>

int num_leds = 12;
Adafruit_NeoPixel ring(num_leds, 2, NEO_GRB + NEO_KHZ800);

const int fan_pin = D1;
const int target_speed = 70;
bool fan_active = false;
char state = 'I';
int pos = 0;

void setup() {
  Serial.begin(115200);
  ring.begin();
  ring.setBrightness(20);
  pinMode(fan_pin, OUTPUT);
  analogWriteRange(255);
  analogWrite(fan_pin, 0);
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'I' || c == 'L' || c == 'T' || c == 'S') {
      state = c;
    } else if (c == 'F') {
      analogWrite(fan_pin, 100);

    } else if (c == 'O') {
      analogWrite(fan_pin, 0);

    }
  }


    ring.clear();
    if (state == 'I') {
      for (int i = 0; i < num_leds; i++) ring.setPixelColor(i, ring.Color(0, 15, 40));
    } else if (state == 'L') {
      for (int i = 0; i < num_leds; i++) ring.setPixelColor(i, ring.Color(0, 140, 255));
    } else if (state == 'T') {
      ring.setPixelColor(pos, ring.Color(0, 180, 255));
    } else if (state == 'S') {
      for (int i = 0; i < num_leds; i++) ring.setPixelColor(i, ring.Color(40, 200, 255));
    }
    ring.show();
  

  pos = (pos + 1) % num_leds;
  delay(50);
}
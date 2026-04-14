#include <Arduino.h>
#include <math.h>

const int pwmOut = 9;                  // pin for toggling relay.
const int pinIR = 0;                   //  A0 pin for IR gun analog reading.
const int warningLED = 2;              // pin for red warning LED.
const int numReadings = 50;
const int sprayErrorSignal = 53;

float DUTYCYCLE = 0.0;
// int WATCHDOG_TIMEOUT = 10000; // 10 seconds in milliseconds.
unsigned long WATCHDOG_TIMEOUT = 600000; // 10 minutes in milliseconds.
unsigned long last_message_time = 0;
bool IS_TIMED_OUT = false;
float ir_voltage = 0;
unsigned long last_blink_time = 0;
int BLINK_INTERVAL = 1000; // 1 second in milliseconds.
bool blink_state = LOW;
float TEMP_WARN_THRESH = 50;


float readings[numReadings];      // the readings from the analog input
int readIndex = 0;              // the index of the current reading
float total = 0;                  // the running total
float average_ir_voltage = 0;                // the average


void setPWM(float dutyCycle) {
  // convert from float to int
  int value = int(255 * dutyCycle);
  if ((value >= 0) && (value <= 255)) {
    analogWrite(pwmOut, value);
    DUTYCYCLE = dutyCycle;
    Serial.print("DUTY CYCLE SET TO: ");
    Serial.println(dutyCycle);
  } else {
    Serial.print("ERROR: 0 >= DUTY CYCLE >= 1, got ");
    Serial.println(dutyCycle);
  }
}

void readIR() {
  Serial.print("IR voltage: ");
  Serial.println(ir_voltage, 3);
}

void readGenerator() {
  int val = digitalRead(sprayErrorSignal);   // read the input pin
  Serial.print("Generator error: ");
  Serial.println(val);
}


void measureIR() {
  ir_voltage = float(analogRead(pinIR))/1024.0*5.0;


  // subtract the last reading:
  total = total - readings[readIndex];
  // read from the sensor:
  readings[readIndex] = ir_voltage;
  // add the reading to the total:
  total = total + readings[readIndex];
  // advance to the next position in the array:
  readIndex = readIndex + 1;

  // if we're at the end of the array...
  if (readIndex >= numReadings) {
    // ...wrap around to the beginning:
    readIndex = 0;
  }

  // calculate the average:
  average_ir_voltage = total / numReadings;

}

void readSerial() {
  if (Serial.available() > 0) {
    // read string until newline
    String input = Serial.readStringUntil('\n');
    if (input.substring(0, 16) == "SET DUTY CYCLE: ") {
      float dutyCycle = input.substring(16).toFloat();
      setPWM(dutyCycle);
    } else if (input.substring(0, 16) == "READ IR") {
      readIR();
    } else if (input.substring(0, 16) == "PING") {
      ping();
    } else if (input.substring(0, 16) == "READ GENERATOR") {
      readGenerator();
    } else {
      Serial.print("INVALID INPUT: ");
      Serial.println(input);
    }
    // Also update current time since last message.
    last_message_time = millis();
    digitalWrite(LED_BUILTIN, HIGH);
    IS_TIMED_OUT = false;
  }
}

void blinkLED() {
  if (millis() - last_blink_time > BLINK_INTERVAL) {
    // at least 1 second has passed since the last blink action.
    if (!blink_state) {
      blink_state = HIGH;
    } else {
      blink_state = LOW;
    }
    digitalWrite(warningLED, blink_state);
    last_blink_time = millis(); // update the time the last blink action was taken.
  }
}

void warnHot() {
  float temperature = (average_ir_voltage - 0.0203)/1.91E-3;
//  Serial.println(temperature);
//  Serial.println(temperature);
  if (temperature > TEMP_WARN_THRESH) {
//  if (IS_TIMED_OUT) {
    blinkLED();
  }
  else {
    digitalWrite(warningLED, LOW);
    blink_state = LOW;
  }
}

void ping() {
    Serial.print("PING");
}

void checkTimeout() {
  if( millis() - last_message_time > WATCHDOG_TIMEOUT ) {
    // If time between now and last message exceeds timeout, set PWM to 0.
    if (!IS_TIMED_OUT) {
      // Don't need to constantly set to low once watchdog times out, just do it once.
      setPWM(0);
      digitalWrite(LED_BUILTIN, LOW);
      IS_TIMED_OUT = true;
    }
  }
}

void setup() {

  //---------------------------------------------- Set PWM frequency for D9 & D10 ------------------------------
  //TCCR1B = TCCR1B & B11111000 | B00000001;    // set timer 1 divisor to     1 for PWM frequency of 31372.55 Hz
  //TCCR1B = TCCR1B & B11111000 | B00000010;    // set timer 1 divisor to     8 for PWM frequency of  3921.16 Hz
  //TCCR1B = TCCR1B & B11111000 | B00000011;    // set timer 1 divisor to    64 for PWM frequency of   490.20 Hz (The DEFAULT)
  //TCCR1B = TCCR1B & B11111000 | B00000100;    // set timer 1 divisor to   256 for PWM frequency of   122.55 Hz
  TCCR1B = TCCR1B & B11111000 | B00000101;    // set timer 1 divisor to  1024 for PWM frequency of    30.64 Hz

  // Set pinModes
  pinMode(pwmOut, OUTPUT);
  pinMode(warningLED, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  pinMode(sprayErrorSignal, INPUT);

  for (int thisReading = 0; thisReading < numReadings; thisReading++) {
    readings[thisReading] = 0;
  }
  // Set serial
  Serial.begin(9600);
  while (!Serial) {
    ; // wait for serial port to connect. Needed for native USB port only
  }
  // initialise current time.
  last_message_time = millis();
  last_blink_time = millis();


}

void loop() {
  measureIR();
  // listen for commands
  readSerial();
  checkTimeout();
  warnHot();
}

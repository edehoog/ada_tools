int pin; // 2 - 8
char set; // P for pulse, F for float, G for ground, R for read
int data; // 1 or 0 back from sensor

void setup() {
  // put your setup code here, to run once:
  Serial.begin(9600); // Initiate serial communication
  Serial.setTimeout(100); // Set serial timeout limit
  pinMode(6, INPUT); // Initiate pin 2 for input
  pinMode(13, OUTPUT); // Set the LED pin for output
}

void loop() {
  // put your main code here, to run repeatedly:
  if (Serial.available() > 0) { // If a command has been sent, begin reading serial character by character
    set = Serial.read(); // P for pulse, F for float, G for ground
    delay(5); // This delay may be needed to have work properly.
    pin = Serial.parseInt(); // 2 - 8
    delay(5); // If not delayed, next character is not correctly read.
    
    // write.
    switch (set) {
      case 'F': // Float pin.
        pinMode(pin, INPUT); // Float pin.
        break;
        
      case 'G': // Ground pin
        pinMode(pin, OUTPUT); // Set pin to output mode.
        digitalWrite(pin, LOW); // Ground pin.
        break;
        
      case 'P': // Pulse
        pinMode(pin, OUTPUT); // Set pin to output mode.
        digitalWrite(pin, LOW); // Ground pin.
        delay(50); // Wait 50 ms.
        pinMode(pin, INPUT); // Float pin.
        break;
        
      case 'R': // Read status of pin.
        pinMode(pin, INPUT); // Set pin to input mode.
        int data = digitalRead(pin); // Get status of pin as 1 or 0.
        Serial.println(data); // Send data back over serial.
        delay(10);
        break;
        
      };
  };
};

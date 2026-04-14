import time
import sys
from spraycoater.central_controller import CentralController

class Dullahan(CentralController):
    def __init__(self):
        self.init_all()

    def run(self):
        print("Testing ultrasonic bath.")
        print("Bath ON")
        ard = self.controllers["arduino"]
        ard.set_pin_high(30)
        time.sleep(5)
        print("Bath OFF")
        ard.set_pin_low(30)

    @property
    def spraycoater(self):
        return self.controllers["spraycoater"]

def main():
    dullahan = Dullahan()
    dullahan.run()
    sys.exit(0)
    print("Finished")

if __name__ == "__main__":
    main()

import unittest
import time
import logging
import statistics
from ada_tools.hotplate.arduino_ssr import ArduinoSSR

# OMEGA_COM_PORT = "COM15"
OMEGA_COM_PORT = "COM23"


class TestArduinoSSR(unittest.TestCase):

    def setUp(self) -> None:
        logging.basicConfig(level=logging.DEBUG)

    def test_set_duty_cycle(self):
        ard = ArduinoSSR(serial_port="COM24")

        # test good values
        self.assertTrue(ard.set_duty_cycle(0.5))
        self.assertTrue(ard.set_duty_cycle(1))
        self.assertTrue(ard.set_duty_cycle(0))

        # test bad values
        self.assertRaises(AssertionError, ard.set_duty_cycle, 2)
        self.assertRaises(AssertionError, ard.set_duty_cycle, -1)

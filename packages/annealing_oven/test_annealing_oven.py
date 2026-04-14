import unittest
import time
import logging
import statistics
from ada_tools.annealing_oven import AnnealingOven

OMEGA_COM_PORT = "COM15"






class TestAnnealingOven(unittest.TestCase):

    def setUp(self) -> None:
        logging.basicConfig(level=logging.DEBUG)
        logging.getLogger('north_c9').setLevel(logging.WARNING)

    def test_connection(self):
        AnnealingOven(omega_com_port=OMEGA_COM_PORT)

    def test_omega_io(self):
        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)

        # test the lid
        print(f"---> GET CURRENT TEMPERATURE")
        temp = annealing_oven.current_temp
        print(f"CURRENT TEMPERATURE: {temp} \N{DEGREE SIGN}C")
        self.assertGreater(temp, 10)  # more than 10 degrees
        self.assertLess(temp, 40)  # less than 40

    def test_dev_board_outputs(self):
        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)

        # test the lid
        print(f"---> CLOSING LID")
        self.assertEqual(annealing_oven.close_lid(), True)
        time.sleep(3)
        print(f"---> OPENING LID")
        self.assertEqual(annealing_oven.open_lid(), False)

        time.sleep(2)

        # test the motor/fan
        print(f"---> SPINNING MOTOR FAN")
        self.assertEqual(annealing_oven.fan_on(), None)  # doesnt actually return anything
        time.sleep(3)
        print(f"---> STOPPING MOTOR FAN")
        self.assertEqual(annealing_oven.fan_off(), None)  # doesnt actually return anything

        time.sleep(2)

        # test the rear/cpu
        print(f"---> SPINNING CPU/SLIDE FAN")
        self.assertEqual(annealing_oven.slide_fan_on(), True)
        time.sleep(3)
        print(f"---> STOPPING CPU/SLIDE FAN")
        self.assertEqual(annealing_oven.slide_fan_off(), False)

    def test_timing(self):
        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)

        annealing_oven.omega.set_setpoint(100)

        # test the on time
        print(f"measuring start time...")
        annealing_oven.omega.stop()
        t = []
        for _ in range(10):
            annealing_oven.omega.stop()
            ts = time.time()
            annealing_oven.omega.run(check=False)
            t.append(time.time() - ts)

        print(f"MEAN START TIME = {(statistics.mean(t))} s")

        # test the off time
        print(f"measuring stop time...")
        t = []
        for _ in range(10):
            annealing_oven.omega.run()
            ts = time.time()
            annealing_oven.omega.stop(check=False)
            t.append(time.time() - ts)

        print(f"MEAN START TIME = {(statistics.mean(t))} s")

        annealing_oven.omega.stop()  # ensure stopped

    def test_cooldown(self):
        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)
        t = 40
        annealing_oven.cool(t)
        self.assertLess(annealing_oven.current_temp, 41)

    def test_bake(self):

        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)
        folder = r"C:\Users\User\zb-test\ANNEAL"

        # preheat first to give all values similar start condition
        annealing_oven.bake(temp=100, ramp_rate=1, hold_time=0,)

    def test_multiple_ramps(self):
        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)
        folder = r"C:\Users\User\zb-test\ANNEAL"

        # preheat first to give all values similar start condition
        # annealing_oven.ramp(100)
        # annealing_oven.cool(40)

        annealing_oven.bake(temp=[70, 100, 150], hold_time=[90, 30, 30], ramp_rate=[1., 1., 1.], folder=folder)

    def test_ramp(self):
        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)
        folder = r"C:\Users\User\zb-test\ANNEAL"

        # preheat first to give all values similar start condition
        annealing_oven.ramp(100)
        annealing_oven.cool(40)

        temp = 220
        rt = 5
        for r in range(8):
            annealing_oven.bake(temp=temp, ramp_time=rt, hold_time=0, folder=folder)

    def test_bake(self):
        annealing_oven = AnnealingOven(omega_com_port=OMEGA_COM_PORT)
        folder = r"C:\Users\User\zb-test\ANNEAL"

        # preheat first to give all values similar start condition
        annealing_oven.bake(temp=500, ramp_rate=10, hold_time=0, folder=folder)
        print()


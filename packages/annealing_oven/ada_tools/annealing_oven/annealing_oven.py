from ada_tools.annealing_oven.omega_cn7500 import OmegaCN7500
from north_c9.controller import C9Controller
import logging
import time
from threading import Thread, Event
import pandas as pd
import numpy as np
import os
import sys
from minimalmodbus import MasterReportedException
from contextlib import contextmanager
from scipy.interpolate import interp1d
from simple_pid import PID as pid_control


logger = logging.getLogger(__name__)

""" Control modes available for the OmegaCN7500 temperature controller """
PID = 0
ON_OFF = 1
MANUAL = 2
PROGRAM = 3

_mode_to_name = {
    PID: 'PID',
    ON_OFF: 'ON/OFF',
    MANUAL: 'MANUAL',
    PROGRAM: 'PROGRAM',
}

""" experimentally determined proportional control values in format temperature:band"""
PROPORTIONAL_BANDS = {
    0: 10,
    150: 5,
    300: 0.1,
}

""" experimentally determined max ramp rates for a given temperature, preheated lid starting from 40 °C, format {°C : °C/s}  """
MAX_RAMP_RATE = {
    50: 2,
    150: 1.30,
    200: 1.05,
    250: 0.85,
    300: 0.65,  # not tested to 300
    1000: 0.65,  # not real
}

""" calculated min ramp times for a given temperature, preheated lid starting from 40 °C, format {°C : s}  """
MIN_RAMP_TIME = {
    50: 3.5,
    150: 85,
    200: 155,
    250: 250,
    300: 400,
}


def calc_max_ramp_rate(temp):
    """ return the linear interpolation of experimental ramp_rate for a given temperature """
    x = sorted(MAX_RAMP_RATE.keys())
    y = [MAX_RAMP_RATE[k] for k in x]
    f = interp1d(x, y)
    return float(f(temp))


def calc_min_ramp_time(temp):
    """ return the linear interpolation of experimental ramp_rate for a given temperature """
    x = sorted(MIN_RAMP_TIME.keys())
    y = [MIN_RAMP_TIME[k] for k in x]
    f = interp1d(x, y)
    return float(f(temp))


def calc_proportional_band(temp):
    """ return the linear interpolation of experimental proportional bands for a given temperature """
    x = sorted(PROPORTIONAL_BANDS.keys())
    y = [PROPORTIONAL_BANDS[k] for k in x]
    f = interp1d(x, y)
    return float(f(temp))


def time2rate(ts, target_temp, start_temp=40):
    """ convert a desired ramp time into a ramp rate """
    return (target_temp - start_temp) / ts


def rate2time(rate, target_temp, start_temp=40):
    """ convert a desired ramp time into a ramp rate """
    return (target_temp - start_temp) / rate


class Omega(OmegaCN7500):
    """ used for when power to the omegaCN7500 can be toggled on/off"""

    def __init__(self,  toggle_func=None, sleep_func=time.sleep, **kwargs):
        self.sleep_func = sleep_func
        self.toggle_func = toggle_func

        # set up omega
        super().__init__(**kwargs)

        # add logging
        self.logger = logger.getChild(self.__class__.__name__)

    def _perform_command(self, functioncode, payload_to_slave):
        with self.lock:
            for i in range(10):
                try:
                    return super()._perform_command(functioncode, payload_to_slave)
                except IOError:
                    self.logger.info(f"OVEN: failed to communicate, attempt number: {i}")
                    self.sleep_func(0.5)
                    if i > 5:
                        if self.toggle_func is not None:
                            self.toggle_func()
            # if failed
            raise ValueError(f"OVEN: failed to communicate with OmegaCN7500")


class AnnealingOven:
    def __init__(self,
                 omega_com_port,  # Refer to OmegaCN7500 manual to find/set these
                 omega_slave_address=42,
                 north_device_serial="FT2URZ3N",
                 lid_output=0,
                 fan_output=0,
                 fan_relay_output=6,
                 sleep_func=time.sleep,
                 toggle_func=None,
                 dev_board=None,
                 **kwargs):
        """
        For controlling the V2 annealing over using an N9 development board and OmegaCN7500 temperature controller

        :param omega_com_port: Serial communication port for the OmegaCN7500, e.g. "COM14"
        :param omega_slave_address: The configured slave address for the OmegaCN7500
        :param north_device_serial: The serial number of the FTDI cable used to connect to the North controller
        :param lid_output: pneumatic output number of North controller used to control the lid
        :param fan_output: motor driver board output number of North controller used to control the convection fan
        :param fan_relay_output: output number of relay controlling rear mounted cooling fan
        :param sleep_func: the function called for any delay/sleep used to override for offline testing,
        """
        self.logger = logger.getChild(__class__.__name__)

        # connect to the omega temperature controller
        self.omega = Omega(toggle_func=toggle_func, sleep_func=sleep_func,
                           portname=omega_com_port, slaveaddress=omega_slave_address)

        # Last resort: reconnect every call to eliminate intermittent/strange communication errors
        # self.omega.close_port_after_each_call = True
        # self.omega.serial.close()  # Goes with above call, required to avoid double port opening
        self.omega.set_hysteresis(0)  # set on/off control hysteresis value

        # connect to the dev board
        if dev_board is None:
            self.dev_board = C9Controller(device_serial=north_device_serial)
        else:
            self.dev_board = dev_board

        # lid relay output
        self.lid_output = lid_output
        # motor
        self.fan_output = fan_output
        # fan on back
        self.fan_relay_output = fan_relay_output
        # for waits or sleeps
        self.sleep_func = sleep_func

        # data variables
        self.start_time = 0
        self.target_temp = None
        self.ramp_time = None
        self.hold_time = None
        self.stage = None

    @property
    def control_mode(self):
        return self.omega.get_control_mode()

    @property
    def current_temp(self):
        for _ in range(10):
            t = self.omega.get_pv()
            # if not connected properly can get invalid readings
            if -50 < t < 800:
                break
            self.sleep_func(0.5)
        return t

    @property
    def lid_open(self):
        """Current state of lid"""
        return self.dev_board.output(self.lid_output)

    def open_lid(self):
        """Opens oven lid to allow retrieval of slide."""
        return self.dev_board.output(self.lid_output, False)

    def close_lid(self):
        """Closes oven lid to hold slide for heating."""
        # For C9 Dev Board
        return self.dev_board.output(self.lid_output, True)

    def start_fans(self):
        self.fan_on()
        self.slide_fan_on()

    def stop_fans(self):
        self.fan_off()
        self.slide_fan_off()

    def fan_on(self, speed=82000):
        """Turns on fan to facilitate circulation."""
        # For BLDC Motor (vel & acc in counts per min. 1 revolution = 1000 counts)
        self.dev_board.spin_axis(self.fan_output, velocity=speed, acceleration=70000)

    def fan_off(self):
        """Turns off fan to allow rest."""
        # For BLDC Motor
        return self.dev_board.spin_axis_stop(self.fan_output)

    def slide_fan_on(self):
        """Turns on slide fan (computer fan)"""
        return self.dev_board.output(self.fan_relay_output, True)

    def slide_fan_off(self):
        """Turns off slide fan (computer fan)"""
        return self.dev_board.output(self.fan_relay_output, False)

    def wait(self, t=0.25):
        """Adapter, in case we want a way to opt in/out of monitoring in omega loops,
        or block to allow for parallelization."""
        self.sleep_func(t)

    @contextmanager
    def accept_slide(self):
        """
        Use this context manager when interacting with oven for slide pick up/drop off.
        """
        # TODO: checking fan state here would be nice
        # check state of lid
        lid_closed = not self.lid_open
        try:
            # open lid and faves
            self.open_lid()
            self.stop_fans()
            yield
        finally:
            if lid_closed:
                self.close_lid()

    @staticmethod
    def _live_monitor(flag, data, record, interval=0.1):
        i = 0
        path = os.path.join(os.getcwd(), 'live_temperature.csv')
        while not flag.is_set():
            data.append(record())
            time.sleep(interval)
            i += 1
            if i > 10:
                try:
                    pd.DataFrame(data).to_csv(path, index=False)
                except PermissionError:
                    logger.warning(f"OVEN: close {path} to keep storing data")
                i = 0

    @staticmethod
    def _monitor(flag, data, record, interval=0.1):
        while not flag.is_set():
            data.append(record())
            time.sleep(interval)

    def _get_record(self):
        """an individual data record for the oven"""
        d = {
            'time(s)': time.time() - self.start_time,  # Time elapsed (s) since start
            'temp(C)': self.current_temp,
            'target_temp': self.target_temp,
            'ramp_time': self.ramp_time,
            'hold_time': self.hold_time,
            'stage': self.stage,
        }
        return d

    def _save_data(self, data, folder):
        df = pd.DataFrame(data)
        if folder is None:
            self.logger.info("OVEN: no folder provided, temperature data not saved")
        else:  # write to file
            file_name = f"{time.strftime('%Y-%m-%d_%H%M%S')}_anneal.csv"  # Default name
            path = os.path.join(folder, file_name)
            if os.path.exists(path):
                self.logger.debug(f"OVEN: path already exists: {file_name}, data will not be saved.")
            else:
                self.logger.debug(f"OVEN: saving temperature data to file: {path}")
                # write to csv
                df.to_csv(path, index=False)

    def stop(self):
        """ turns off heater and fans """
        self.omega.stop()
        self.stop_fans()
        self.open_lid()

    def ramp(self, temp, ramp_rate=0):
        """ ramp oven to target temperature with given ramp_time (s), defaults to as fast as possible. """

        # round temp to 1 decimal place as that is all that is supported
        temp = round(temp, 1)

        assert ramp_rate > 0, "ramp_rate must be greater than 0"

        if ramp_rate > calc_max_ramp_rate(temp):
            logger.info(f"OVEN: ramp_rate greater than maximum, ramping as fast as possible")
            ramp_rate = 10

        self.logger.info(f"OVEN: target ramp rate set to: {ramp_rate} °C/s")
        expected_time = rate2time(min(ramp_rate, calc_max_ramp_rate(temp)), target_temp=temp, start_temp=self.current_temp)
        self.logger.info(f"OVEN: expected max ramp time: {expected_time} s")

        # variables
        duty_cycle = 0
        mode = ON_OFF
        period = 1

        # stop controller
        self.omega.stop()

        # set and verify temperature controller mode
        self.omega.set_control_mode(mode)
        self.logger.debug(f"OVEN: control mode set to: {self.omega.get_control_mode()}")
        assert self.omega.get_control_mode() == _mode_to_name[mode], f"controller set not set to desired mode: {_mode_to_name[mode]}"

        self.omega.set_setpoint(temp)
        sp = self.omega.get_setpoint()
        assert sp == temp, f"FAILED to set target bake_temp to {temp} °C, "f"actual setpoint: {sp} °C"
        self.logger.debug(f"OVEN: target temperature set to: {sp} °C")

        # start convection
        self.close_lid()
        self.fan_on()

        # for data recording
        self.target_temp = temp

        # create an external PID for the ramp rate
        pid = pid_control(1, 0.1, 0.05, setpoint=ramp_rate, output_limits=(0., 1.), sample_time=period * 0.95)
        ramp_rates = []

        # PWM loop
        start_time = time.time()
        while self.current_temp < temp:
            on_time = period * duty_cycle
            off_time = period - on_time

            start_temp = self.current_temp
            self.omega.run()
            self.wait(on_time)
            if off_time > 0:
                self.omega.stop()
                self.wait(off_time)
            end_temp = self.current_temp

            # calculate the rate and adjust the duty cycle
            rate = (end_temp - start_temp) / period
            ramp_rates.append(rate)
            duty_cycle = pid(rate)
            self.logger.debug(f"OVEN: observed ramp rate of: {round(rate, 3):.3f} °C/s, setting new duty_cycle of: {round(duty_cycle, 3):.3f}")

            _et = time.time() - start_time
            if _et > (expected_time * 3.0):
                self.logger.warning(f"OVEN: failed to reach temperature after time: {round(_et)} s, ABORTING")
                self.omega.stop()
                break

            self.logger.debug(f"OVEN: current temperature: {self.current_temp:.2f} °C")
            output_str = f'\rramping: observed ramp rate of: {round(rate, 3):.3f} \tduty cycle: {round(duty_cycle, 3):.3f}\tcurrent temperature: {self.current_temp:.2f} °C \telapsed time: {round(_et)} s'
            sys.stdout.write(output_str)
            sys.stdout.flush()

        measured_ramp_time = time.time() - start_time
        self.logger.debug(f"OVEN: reached temp {self.current_temp:.2f} °C in {measured_ramp_time:.2f} s, mean ramp rate of: {np.mean(ramp_rates):.2f} °C/s")

        return measured_ramp_time

    def hold(self, temp, ts):
        """ """
        if ts > 0:
            self.omega.set_control_mode(ON_OFF)
            self.logger.debug(f"OVEN: control mode set to: {self.omega.get_control_mode()}")
            self.omega.set_setpoint(temp + 10)  # set to higher value

            period = 1
            duty_cycle = 0

            pid = pid_control(1, 0.1, 0.05, setpoint=temp, output_limits=(0., 1.), sample_time=period * 0.95)
            temps = []

            # PWM loop
            start_time = time.time()
            while time.time() < (start_time + ts):
                _et = time.time() - start_time
                on_time = period * duty_cycle
                off_time = period - on_time

                self.omega.run()
                self.wait(on_time)
                if off_time > 0:
                    self.omega.stop()
                    self.wait(off_time)
                ctemp = self.current_temp

                # calculate the error and adjust the duty cycle
                temps.append(ctemp)
                duty_cycle = pid(ctemp)
                self.logger.debug(f"OVEN: observed temperature of : {round(ctemp, 1):.1f} °C, setting new duty_cycle of: {round(duty_cycle, 3):.3f}")
                output_str = f'\rholding: current temperature: {self.current_temp:.2f} °C \telapsed time: {round(_et)} s'
                sys.stdout.write(output_str)
                sys.stdout.flush()

    def cool(self, target_temp=40):
        """Open up, turn off heater, and cool to 'target_temperature' """

        cool_step_time = 30

        # step 1: turn off oven
        while self.omega.is_running():
            self.omega.stop()
        self.fan_off()
        self.wait(cool_step_time)

        # step 2: open lid
        self.open_lid()
        self.wait(cool_step_time)

        # step 3: turn on fans
        self.fan_on()
        self.slide_fan_on()

        # Wait for slide to cool down
        start_time = time.time()
        while self.current_temp > target_temp:
            self.wait()
            _et = time.time() - start_time
            output_str = f'\rcooling: current temperature: {self.current_temp:.2f} °C \telapsed time: {round(_et)} s'
            sys.stdout.write(output_str)
            sys.stdout.flush()

        self.fan_off()
        self.slide_fan_off()

    def bake(self, temp, ramp_rate=10, hold_time=0, cool_temp=40, folder: str = None):
        """
        Performs a sequence of 'ramp', 'hold' and 'cool' with given parameters.

        :param temp: target temperature for both RAMP and HOLD stages
        :param ramp_rate: desired ramp rate (C/s) for RAMP stage, there is an upper limit of feasible values based on desired temperature, defaults to 10 (as fast as possible)
        :param hold_time: desired length of time (s) temperature will be held at 'temp' (excluding RAMP and COOL times), default 0
        :param cool_temp: temperature to cool slide/oven to after RAMP and HOLD stages, default 40
        :param folder: optional folder path to save time series temperature data
        :return: DataFrame of time series temperature data
        """
        # for multiple ramps
        if isinstance(temp, list):
            temps = temp
            assert len(temps) == len(ramp_rate) == len(hold_time), f'must provide ramp_rate and hold_time for each temperature'
            ramps = ramp_rate
            holds = hold_time
        else:
            temps = [temp]
            ramps = [ramp_rate]
            holds = [hold_time]

        # set variables for recording
        self.start_time = time.time()
        self.stage = ''
        data = []

        # start recording in separate thread
        flag = Event()
        monitor_thread = Thread(target=self._monitor, kwargs=dict(flag=flag, data=data, record=self._get_record))
        monitor_thread.start()

        # for multiple ramps
        for t, r, h in zip(temps, ramps, holds):
            self.stage = f"RAMP"
            self.target_temp = t
            self.ramp_time = r
            self.hold_time = h

            # RAMP to temperature
            self.logger.info(f"OVEN: starting RAMP from {self.current_temp} --> {t} °C at {r} °C/s")
            self.ramp(t, ramp_rate=r)

            # HOLD temperature
            if h > 0:
                self.stage = f"HOLD"
                self.logger.info(f"OVEN: starting HOLD for {h} s")
                self.hold(t, h)

        # COOL to temperature
        self.stage = f"COOL"
        self.logger.info(f"OVEN: starting COOL to {cool_temp} °C")
        self.cool(cool_temp)

        # stop monitor thread
        flag.set()
        monitor_thread.join()

        # optionally store data
        df = pd.DataFrame(data)
        self._save_data(data, folder)

        return df


# Previous PID settings used

# Set PID saved profiles (0-3 user input, 4 = AUTO)
# These parameters were used for the first over heater, they are not tuned to the new heater

# self.omega.set_pid_parameters_profile(0)
# self.omega.set_pid_setpoint(50)
# self.omega.set_proportional_value(9.2)
# self.omega.set_integral_value(49)
# self.omega.set_derivative_value(6)
#
# self.omega.set_pid_parameters_profile(1)
# self.omega.set_pid_setpoint(80)
# self.omega.set_proportional_value(8.5)
# self.omega.set_integral_value(27)
# self.omega.set_derivative_value(6)
#
# self.omega.set_pid_parameters_profile(2)
# self.omega.set_pid_setpoint(110)
# self.omega.set_proportional_value(7.4)
# self.omega.set_integral_value(22)
# self.omega.set_derivative_value(5)
#
# self.omega.set_pid_parameters_profile(3)
# self.omega.set_pid_setpoint(140)
# self.omega.set_proportional_value(5)
# self.omega.set_integral_value(2)
# self.omega.set_derivative_value(6)
#
# # Set PID to Auto. Looks up Setpoint value of each PID setting, and assigns PID values.
# self.omega.set_pid_parameters_profile(4)
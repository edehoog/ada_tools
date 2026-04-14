import serial
import time
import logging
import re
import numpy as np

LOGGER = logging.getLogger(__name__)

SET_DUTY_CYCLE = "SET DUTY CYCLE: {}"
SET_RESPONSE = "DUTY CYCLE SET TO: "
ERROR_RESPONSE = "ERROR:"
READ_IR = "READ IR"
READ_RESPONSE = "IR voltage: "
PING = "PING"

class ArduinoSSR:

    def __init__(self,
                 serial_port: str,
                 emulate=False,
                 baudrate=9600,
                 sleep_func=time.sleep,
                 **kwargs):
        """
        Creating arduino object
        :param serial_port: ser port to which arduino is connected
        :param emulate: boolean, True if we want to use emulated data
        :param logger: for logging
        :param kwargs: other arguments for slack bot
        """
        self.serial_port = serial_port
        self.baudrate = baudrate
        self.logger = LOGGER.getChild(self.__class__.__name__)
        self.emulate = emulate

        self.zzz = sleep_func

        # Emulate for offline running test for on robot
        if not self.emulate:
            self.logger.info('ARDUINO SSR: Trying to establish a connection...')
            # try to open a connection - if previous connection was not closed - close it
            try:
                self.ser = serial.Serial(serial_port, baudrate=baudrate, timeout=1)

            except (IOError, serial.SerialException):
                self.logger.warning(f'ARDUINO SSR: FAILED to establish connection with arduino through port {serial_port}')
                raise

            finally:
                # close the serial port in case it has been open
                try:
                    self.ser.close()
                except AttributeError as e:
                    self.logger.warning(f'ARDUINO SSR: FAILED to connect to arduino - make sure arduino is plugged in')
                    raise e

            # try re-opening the port
            try:
                self.ser = serial.Serial(serial_port, baudrate=baudrate, timeout=1)

            except (IOError, serial.SerialException):
                self.logger.warning(f'ARDUINO SSR: FAILED to establish connection to arduino through port {serial_port}')
                raise

            # wait for arduino restart
            self.zzz(1)

            self.logger.info('ARDUINO SSR: Connection established - SUCCESS')

            # clear the buffers
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()

    def _format_line(self, line):
        s = ""
        try:
            line = line.decode()
            s = line.rstrip()
        except UnicodeDecodeError:
            self.logger.warning(f"ARDUINO SSR: failed to decode line - '{line}'")
        return s

    def _get_value(self, resp):
        v = -1
        try:
            v = float(resp.split(": ")[1])
        except:
            self.logger.warning(f"ARDUINO SSR: failed to extract value - '{resp}'")
        return v

    def set_duty_cycle(self, duty, attempts=10):
        # round to two digits
        dc = round(float(duty), 2)

        assert 0 <= dc <= 1, f"ARDUINO SSR: duty cycle must be between 0 and 1, got: {dc}"

        # clear buffer
        self.ser.reset_input_buffer()
        # send to arduino
        msg = SET_DUTY_CYCLE.format(dc)
        self.logger.debug(f"ARDUINO SSR: sending message - '{msg}'")
        self.ser.write(msg.encode())


        # success = False
        # for i in range(attempts):
        #     # clear buffer
        #     self.ser.reset_input_buffer()
        #     # send to arduino
        #     msg = SET_DUTY_CYCLE.format(dc)
        #     self.logger.debug(f"ARDUINO SSR: sending message - '{msg}'")
        #     self.ser.write(msg.encode())
            # self.zzz(0.1)
            # # read response
            # response = self._format_line(self.ser.readline())
            # self.logger.debug(f"ARDUINO SSR: response - '{response}'")
            # if SET_RESPONSE in response:
            #     v = self._get_value(response)
            #     if v == dc:
            #         self.logger.info(f"ARDUINO SSR: PWM set to {round(100*dc, 0)} % duty cycle")
            #         success = True
            #         break
            # elif ERROR_RESPONSE in response:
            #     self.logger.warning(f"ARDUINO SSR: error in setting duty cycle - '{response}'")
            #     break
            # # otherwise wait before retrying
            # self.zzz(0.1)

        # return success

    def read_ir(self):
        self.ser.reset_input_buffer()
        msg = READ_IR
        self.logger.debug(f"ARDUINO SSR: sending message - '{msg}'")
        self.ser.write(msg.encode())
        self.zzz(0.25)
        response = self._format_line(self.ser.readline())
        self.logger.debug(f"ARDUINO SSR: response - '{response}'")
        if READ_RESPONSE in response:
            v = self._get_value(response)
            self.logger.info(f"ARDUINO SSR: IR gun returned {v} volts")
            # success = True
            return v
        else:
            self.logger.warning(f"Failed to read IR temp - {response}")

    def ping(self):
        self.ser.reset_input_buffer()
        msg = PING
        self.logger.debug(f"ARDUINO SSR: sending message - '{msg}'")
        self.ser.write(msg.encode())
        # self.zzz(1)
        # response = self._format_line(self.ser.readline())
        # self.logger.debug(f"ARDUINO SSR: response - '{response}'")
        # if PING not in response:
        #     # v = self._get_value(response)
        #     # self.logger.info(f"ARDUINO SSR: IR gun returned {v} volts")
        #     # # success = True
        #     # return v
        # # else:
        #     self.logger.warning(f"Unreturned ping message from Arduino.")

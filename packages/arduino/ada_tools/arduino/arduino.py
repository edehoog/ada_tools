import serial
import time
import logging
import threading
import numpy as np

logger = logging.getLogger(__name__)

# possibly temporary home
_DEFAULT_VAL_UPON_FAILURE = 0
_EMULATED_VAL = 999


class Arduino:
    """
    CLASS FOR ACCESSING SENSOR DATA
    """
    def __init__(self,
                 serial_port: str,
                 emulate=False,
                 baudrate=9600,
                 logger=logger,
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
        self.logger = logger.getChild(self.__class__.__name__)
        self.emulate = emulate

        # Emulate for offline running test for on robot
        if not self.emulate:
            self.logger.info('ARDUINO: Trying to establish a connection...')
            # try to open a connection - if previous connection was not closed - close it
            try:
                self.ser = serial.Serial(serial_port, baudrate=baudrate, timeout=1)

            except (IOError, serial.SerialException):
                self.logger.warning(f'ARDUINO: FAILED to establish connection with arduino through port {serial_port}')
                raise

            finally:
                # close the serial port in case it has been open
                try:
                    self.ser.close()
                except AttributeError as e:
                    self.logger.warning(f'ARDUINO: FAILED to connect to arduino - make sure arduino is plugged in')
                    raise e

            # try re-opening the port
            try:
                self.ser = serial.Serial(serial_port, baudrate=baudrate, timeout=1)

            except (IOError, serial.SerialException):
                self.logger.warning(f'ARDUINO: FAILED to extablish connection to arduino through port {serial_port}')
                raise

            # wait for arduino restart
            time.sleep(2)

            self.logger.info('ARDUINO: Connection established - SUCCESS')

            # clear the buffers
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()

    def reconnect(self, time_out=3*60):
        """
        Attempts to reconnect to arduino within a period of time given
        :param time_out: the length of time it tries to reconnect for
        :return:
        """
        # reconnect flag
        reconnected = False

        self.logger.warning(f'ARDUINO: reconnect sequence has been initiated - will attempt to reconnect for {time_out} s')

        # close an interrupted connection
        self.ser.close()

        for i in range(0, time_out):

            # wait for one second
            time.sleep(1)

            # try opening new connection
            try:
                self.ser = serial.Serial(self.serial_port, baudrate=self.baudrate, timeout=1)
            except Exception:
                # close a failed connetion - just in case
                self.ser.close()
                pass

            # check if the serial communication port has been open
            if self.ser.is_open:
                reconnected = True
                self.logger.warning(f'ARDUINO: Successfully reconnected!')
                break

            self.logger.warning(f'ARDUINO: attempting to reconnect - {time_out-(i+1)} seconds left')

        # check reconnection flag after the time out has been reached - raise an exception if the reconnection
        # routine was unsuccessful
        if not reconnected:
            self.logger.warning(f'ARDUINO: Failed to reconnect...'
                                f'proceeding to run zippleback without sensor feedback')
            self.emulate = True

    def _reset(self):
        """
        Function for resetting arduino via a C9 controller
        :return:
        """
        logger.info(f'ARDUINO: Resetting arduino via relay {self.Relay.output}')
        self.Relay.on()
        time.sleep(0.1)
        self.Relay.off()
        time.sleep(0.1)
        logger.info(f'ARDUINO: Arduino was reset')

    @staticmethod
    def _find_data_in_string(line, string_format, data_identifier):
        """
        General method for extract extract a data from the line that is read from ser
        :param line: a string that has just been read from ser
        :param string_format: string that defines a format of the line with dta placeholder in there
        :param data_identifier: placeholder that identifies data within general string_format
        :return: tuple of start and end indecies of data
        """
        # when does the data start
        data_start = string_format.find(data_identifier)

        # check if the line is a specified string format
        if string_format[:data_start] in line:
            # extract data as per string format
            data_end = line.find(string_format[(data_start + len(data_identifier)):])

        else:
            data_end = None

        return data_start, data_end

    def _read_sensor(self, string_format, data_identifier, timeout_count, retry_count=0, buffer_length=5, retry=3):
        """
        General method for reading any sensor data
        :param string_format: string that defines a format of the line with data placeholder in there
        :param data_identifier: placeholder that identifies data within general string_format
        :param timeout_count: the number of lines that are search with giver string format
        :return: returns data if string format matches the output from the ser, None if time_out
                count has been reached
        """
        try:
            self.default_failed_val = _DEFAULT_VAL_UPON_FAILURE

            self.ser.reset_input_buffer()
            time.sleep(0.0001)

            for attempt in range(timeout_count):
                # read a line from ser monitor - output bits
                buffer = []
                for reads in range(buffer_length):
                    buffer.append(self.ser.readline())

                buffer = list(reversed(buffer))

                for line in buffer:
                    try:
                        # decode a line from bits into a string
                        line = line.decode()
                    except UnicodeDecodeError('ARDUINO: Failed to decode...ignoring current string'):
                        continue

                    # strip return and new line characters
                    line = line.rstrip()

                    # first check if the line with temp data has been read
                    data_start, data_end = self._find_data_in_string(line, string_format, data_identifier)

                    if not ((data_start and data_end) is None):
                        reading = line[data_start:data_end]
                        # convert value to float
                        try:
                            reading = float(reading)
                        except ValueError:
                            if retry_count < retry:
                                self.logger.warning(f'ARDUINO: Failed to convert {reading} '
                                                    f'into a float assigning - retrying...attempt {retry_count+1}')
                                reading = self._read_sensor(string_format=string_format,
                                                            data_identifier=data_identifier,
                                                            timeout_count=timeout_count,
                                                            retry_count=retry_count+1)
                            else:
                                self.logger.warning(f'ARDUINO: Failed to convert {reading} '
                                                    f'into a float assigning it a value of {self.default_failed_val}')
                                reading = self.default_failed_val
                        finally:
                            return reading

                # check if the timeout has been reached
                if attempt == timeout_count-1:
                    raise ValueError(f'ARDUINO: Timed out reading data! '
                                     f'Data of the format "{string_format}" was not found')

        # this catches all the exceptions that can arise if arduino loses power
        except Exception:
            self.logger.warning(f'ARDUINO: It seems that arduino got disconnected - please check a connection')
            # attempt to reconnect arduino
            self.reconnect()

    def read_dial_width(self,
                        string_format='DI(W): {data} units',
                        data_identifier='{data}',
                        timeout_count=5):
        """
        Reads pressure sensor on Slide Handler
        :param string_format: string that defines a format of the line with data placeholder in there
        :param data_identifier: placeholder that identifies data within general string_format
        :param timeout_count: the number of lines that are search with giver string format
        :return:
        """
        try:
            if self.emulate:
                val = np.random.normal(34.5, 10)
                time.sleep(0.1)
            else:
                val = self._read_sensor(string_format=string_format,
                                        data_identifier=data_identifier,
                                        timeout_count=timeout_count)
        except:
            self.logger.exception()
            return _DEFAULT_VAL_UPON_FAILURE

        return val

    def read_dial_thickness(self,
                            string_format='DI(TH): {data} units',
                            data_identifier='{data}',
                            timeout_count=5):
        """
        Reads pressure sensor on Slide Handler
        :param string_format: string that defines a format of the line with data placeholder in there
        :param data_identifier: placeholder that identifies data within general string_format
        :param timeout_count: the number of lines that are search with giver string format
        :return:
        """
        try:
            if self.emulate:
                val = np.random.normal(34.5, 10)
                time.sleep(0.1)
            else:
                val = self._read_sensor(string_format=string_format,
                                        data_identifier=data_identifier,
                                        timeout_count=timeout_count)
        except:
            self.logger.exception()
            return _DEFAULT_VAL_UPON_FAILURE

        return val


if __name__ == '__main__':
    arduino = Arduino(emulate=True, serial_port='blah')
    file_path = '/Users/alexproskurin/PycharmProjects/zippleback'
    fine_name = 'test.csv'
    function = arduino.read_pressure_sh()
    stop_thread = False
    save = threading.Thread(target=arduino.poll_and_save, args=(file_path, fine_name, function,))
    save.start()
    time.sleep(5)
    stop_thread = True
    save.join()

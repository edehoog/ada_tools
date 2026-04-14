import logging
import serial
import time
logger = logging.getLogger(__name__)


class WeighStationScientech():
    def __init__(self,
                 serial_port,
                 emulate=False,
                 **kwargs
                 ):
        """
        A class for describing an on-deck pneumatic holder with a built in weigh station.
        Author: Kevin Dettelbach
        Modified by: Ray Zhang and Alex Proskurin
        :param location: location of the index of the weigh station
        :param output: output number for controlling the pneumatic holder
        :param comport: comport which the weigh scale is communicating on (on the C9 controller)
        :param height: height of where vials should be placed for the weigh scale
        :param x_offset: x offset from index (mm)
        :param y_offset: y offset from index (mm)
        :param kwargs: additional keyword arguments for OnDeckPneumaticHolder and SerialComponent
        """
        self.emulate = emulate
        self.max_reads = 100
        self.serial_port = serial_port
        self.vial = None
        # setup logger after RStation
        self.logger = logger.getChild(self.__class__.__name__)
        if not self.emulate:
            self.ser = serial.Serial(self.serial_port, timeout=60)  # hard coded for zippleback PC com port
            logger.info(f'WEIGH SCALE: communicating over port {self.ser.name}.')
            # set up scale options, wait one sec between sends - refer to scale manual for meaning of commands
            self._send_string('GRAMS')
            time.sleep(1.)
            self._send_string('SSOFF')
            time.sleep(1.)
            self._send_string('CSOFF')
            time.sleep(1.)

    def __repr__(self):
        return f'{self.__class__.__name__}({self.serial_port})'

    def __str__(self):
        return self.__repr__()

    def _send_string(self, sendstring):
        finalstring = '\r' + sendstring + '\r'
        self.ser.reset_input_buffer()
        return self.ser.write(bytes(finalstring, 'ascii'))

    def _read_string(self, length=16, terminator=None):
        if terminator is None:
            return self.ser.read(length).decode('utf-8')
        else:
            return self.ser.read_until(terminator=terminator).decode('utf-8')

    def tare(self, tare_delay=5):
        """Tares the weigh scale"""
        if not self.emulate:
            time.sleep(tare_delay)  # wait for vibration to die down
            self._send_string('TARE')
            data_point = self._read_string(16)
            logger.info(f'WEIGH SCALE: tare returned: {data_point}')

    def read_raw(self):
        if not self.emulate:
            self._send_string('SEND')
            data = self._read_string(terminator=b'\r')
            data = data.strip(' ')
            data = data.split(' ')[0]
            try:
                data = float(data)
            except:
                data = 0
            return data
        else:
            import numpy as np
            time.sleep(0.2)
            return np.random.normal(10, 1)

    def clear(self):
        """Clears the weigh scale - does not tare"""
        # Unused outside test_vial_tray
        self._send_string('CLEAR')

    def close_port(self):
        self.ser.close()

    def _read_and_validate_weight(self):
        valid_data = False
        num_reads = 0  # after max_reads, return what you have
        while not valid_data:
            self._send_string('SEND')
            read_data = self._read_string(terminator=b'\r')
            num_reads += 1
            if len(read_data) > 0:  # check to see if data returned
                if 'OL' in read_data:
                    # overload
                    return 'OL'
                proc_data_point = read_data.split(' ')  # split data in separate words
                # check if the reading is stable 'OK' for stable ??? for unstable
                if 'OK' in proc_data_point[-1] or num_reads > self.max_reads:
                    for x in range(0, len(proc_data_point)):  # search for valid floating point mass
                        if proc_data_point[x].count('.') == 1 and proc_data_point[x][0] != '.':
                            ret_data = float(proc_data_point[x])
                            valid_data = True
                            break
        return ret_data

    def current_mass(self, stable=True):
        """
        Outputs the current stable mass read out
        a direct reading is a str in the form 'mass units OK'
        OK is at end of string if weight is stable
        Example: '0.0268 g OK' where 0.0268 is the mass, 'g' is grams
        """
        if self.emulate:
            import numpy as np
            final_weight = np.random.normal(3,1)
            time.sleep(0.5)
        else:
            logger.info('WEIGH SCALE: begin weigh')
            data_list = []
            test_count = 0
            if stable:
                while test_count < 10:  # will weigh up to 10 times to get two similar weights
                    test_count += 1
                    weight = self._read_and_validate_weight()
                    logger.info(f'WEIGH SCALE: weigh #{test_count}  - scale returned: {weight} g')
                    if weight == 'OL':
                        return 1000
                    if len(data_list) > 0:  # need at least two values to compare
                        found_match = False
                        for data in data_list:
                            if abs(data - weight) < 0.005:
                                found_match = True
                                data_list.append(weight)
                                logger.info('WEIGH SCALE: weights agree within 0.005 g - proceeding')
                                break
                        if found_match:
                            break
                        else:
                            logger.warning(f'WEIGH SCALE: measured values ({data_list})do not agree - remeasuring after 2 secs')
                            time.sleep(2.)
                    data_list.append(weight)
                final_weight = data_list[-1]
            else:
                final_weight = self._read_and_validate_weight()
        return final_weight


if __name__ == '__main__':
    ws = WeighStationScientech(serial_port='COM4')
    while True:
        print(ws.read_raw())
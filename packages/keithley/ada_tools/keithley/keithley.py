import logging
import visa
import time

logger = logging.getLogger(__name__)


class Emulate:
    """
    class for emulating connecting to a Keithley
    """
    def __init__(self, *args, **kwargs):
        pass

    def query(*args, **kwargs):
        return -999

    def __getattr__(self, _):
        return lambda x: None


class PSU:
    """
    A basic class for communicating with Keithley power supplies tested with 2231A and 2260B-30-72
    """

    def __init__(self, port_name, emulate=False):
        # setup logging
        self.logger = logger.getChild(self.__class__.__name__)
        # define default connection settings that will be used later
        self.port_name = port_name

        # visa settings
        self.id_string = 1
        self.timeout = 20000
        self.do_reset = 1
        self.rm = visa.ResourceManager()

        # state variable
        self._state = 0

        if emulate:
            self.instrument_resource = Emulate()
        else:
            self._connect()

    def _connect(self):
        # opens desired resource and sets it variable my_instrument
        self.instrument_resource = self.rm.open_resource(self.port_name, baud_rate=9600, data_bits=8)
        self.instrument_resource.write_termination = '\n'
        self.instrument_resource.read_termination = '\n'
        self.instrument_resource.send_end = True
        self.instrument_resource.StopBits = 1

        if self.id_string == 1:
            logger.info(self.instrument_resource.query("*IDN?"))
        self.instrument_resource.write('SYST:REM')

        self.instrument_resource.timeout = self.timeout

        if self.do_reset == 1:
            self.instrument_resource.write('*RST')
        return self.instrument_resource

    def disconnect(self):
        self.instrument_resource.write('SYST:LOC')
        self.instrument_resource.close()
        return

    def _select_channel(self, channel):
        self.instrument_resource.write(f"INST:NSEL {int(channel)}")
        return

    def set_voltage(self, voltage, channel):
        self._select_channel(channel)
        self.instrument_resource.write(f"VOLT {float(voltage)}")
        return

    def set_current(self, current, channel):
        self._select_channel(channel)
        self.instrument_resource.write(f"CURR {float(current)}")

    def on(self, delay=0.):
        self.instrument_resource.write("OUTP 1")
        self._state = 1
        time.sleep(delay)

    def off(self, delay=0.):
        self.instrument_resource.write("OUTP 0")
        self._state = 1
        time.sleep(delay)

    def toggle(self, delay=0.):
        state = (self._state + 1) % 2  # toggel state
        self.instrument_resource.write(f"OUTP {int(state)}")
        self._state = state
        time.sleep(delay)

    def get_voltage(self, channel):
        self._select_channel(channel)
        return float(self.instrument_resource.query("MEAS:VOLT?"))

    def get_current(self, channel):
        self._select_channel(channel)
        return float(self.instrument_resource.query("MEAS:CURR?"))

    def send(self, string):
        self.instrument_resource.write(string)
        return

    def query(self, string):
        return self.instrument_resource.query(string)


if __name__ == '__main__':
    # connect to instrument
    k2260b = PSU(port_name="ASRL5::INSTR")

    # set to 5V 1 A
    k2260b.set_voltage(3.5, channel=0)
    k2260b.set_current(1, channel=0)

    # set output state to on
    k2260b.on()

    # set output state to off
    k2260b.off()

    while True:
        i = input("press any key to toggle output, 'exit' to disconnect \n")
        if i == 'exit':
            break

        # toggle output state
        k2260b.toggle(delay=0.5)

        # get the current and voltage readings
        print(f"Voltage: {k2260b.get_voltage(channel=0)} V, Current: {k2260b.get_current(channel=0)} A \n")

    # disconnect from instrument
    k2260b.disconnect()





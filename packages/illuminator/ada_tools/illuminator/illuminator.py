from ada_tools.ssh_communicator.ssh_communicator import SSHCommunicator


class Illuminator:
    RED = [255, 0, 0, 0]
    GREEN = [0, 255, 0, 0]
    BLUE = [0, 0, 255, 0]
    WHITE = [0, 0, 0, 255]
    OFF = [0, 0, 0, 0]

    _name = 'illuminator'

    RPI_INIT_COMMAND = 'sudo python3 /home/pi/artemis/rgb_loop_pi.py'

    def __init__(self, host, username, password=None):
        self._rpi_connection = SSHCommunicator(host, username, password)
        self.output, self.input = self._rpi_connection.send_command(Illuminator.RPI_INIT_COMMAND)

        self._last = [] * 4

    def _set_color(self, color_arr, brightness=1.):
        self._last = [int(int(val) * brightness) for val in color_arr]
        color = ''
        for num, val in enumerate(self._last):
            if num != 0:
                color += ',' + str(val)
            else:
                color += str(val)
        self._rpi_connection.send_input(color)

    def red(self, brightness=1.):
        self._set_color(Illuminator.RED, brightness)
        pass

    def blue(self, brightness=1.):
        self._set_color(Illuminator.BLUE, brightness)
        pass

    def green(self, brightness=1.):
        self._set_color(Illuminator.GREEN, brightness)
        pass

    def white(self, brightness=1.):
        self._set_color(Illuminator.WHITE, brightness)
        pass

    def off(self):
        self._set_color(Illuminator.OFF)

    def set_rgb(self, r, g, b, w=0):
        color = f'{g}' + f'{r}' + f'{b}' + f'{w}'
        self._set_color(color)
        pass


if __name__ == '__main__':
    import time

    illuminator = Illuminator('raspberrypi', 'pi')

    while True:
        illuminator.red()

        time.sleep(1)

        illuminator.green()

        time.sleep(1)

        illuminator.blue()

        time.sleep(1)

        illuminator.white()

        time.sleep(1)

        illuminator.red(brightness=0.1)

        time.sleep(1)

        illuminator.green(brightness=0.1)

        time.sleep(1)

        illuminator.blue(brightness=0.1)

        time.sleep(1)

        illuminator.white(brightness=0.1)

        time.sleep(1)

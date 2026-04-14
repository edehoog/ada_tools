import logging
import time
import warnings

from ada_core.dependencies.interface import controller
from ada_core.components.joints import PrismaticJoint

logger = logging.getLogger(__name__)


class RotaryShutter:
    def __init__(self, arduino, axis, **kwargs):
        """
        A class defining a rotary shutter controlled by the C9 (Built by Fraser Parlane and Ben MacLeod on 2018-12-18 using components from Allan Hendry's slide feeder prototype)
        2018-12-18: This class and the associated rotary shutter mechanism has been tested to be reliable for 100 cycles
        2019-07-03: The mechanism has been replaced by Henry's upgrade,
        which itself has proven reliable for roughly 5000 cycles.

        :param axis: axis that the shutter is operating on. A value of -1 indicates the shutter is to be human-operated.
        :param kwargs: Initialization keywords for PrismaticJoint
        """

        self.logger = logger.getChild(self.__class__.__name__)
        self.state = 'none'
        self.axis = axis
        self.arduino = arduino

        self._init_shutter_position()

    def init_shutter_position(self):
        warnings.warn('Shutter moves to start when it initializes. Please do not call this unless absolutely necessary.'
                      , DeprecationWarning)
        self._init_shutter_position()

    def _init_shutter_position(self):
        """
        Moves the shutter to the closed position, from any starting point in its rotation.
        """
        self.arduino.send_command_get_response("close_vis")  # close a few times to guarentee that shutter is closed
        time.sleep(0.5)
        self.arduino.send_command_get_response("close_vis")
        time.sleep(0.5)
        self.arduino.send_command_get_response("close_vis")

        # Log the arm as being in the home position.
        self.state = 'home'

    def block_beam(self):
        """
        Closes the shutter to block the transmittance lens, setting up for reflection configuration.
        """
        if self.axis == -1:
            self.logger.info('Please move the spectrometer shutter to the BLOCKING position, then press enter.')
            input()
        elif self.state != 'block':
            self.arduino.send_command_get_response("close_vis")
            self.state = 'block'

    def unblock_beam(self):
        """
        Opens the shutter to unblock the transmittance lens, setting up for transmission configuration.
        """

        if self.axis == -1:
            self.logger.info('Please move the spectrometer shutter to the UNBLOCKED position, then press enter.')
            input()
        elif self.state != 'unblock':
            self.arduino.send_command_get_response("open_vis")
            self.state = 'unblock'


# stress testing loop for this class and the associated ruotary shutter
if __name__ == '__main__':


    # while True:
        # rotary_shutter = RotaryShutter(**rotary_shutter_profile)
        #
        # rotary_shutter._move_to_rotational_position(position=2)
        #
        # time.sleep(2)
    #
    while True:
        rotary_shutter = RotaryShutter(axis=5)
        for iCycle in range(50):
            rotary_shutter.block_beam()
            time.sleep(0.5)
            rotary_shutter.unblock_beam()
            time.sleep(0.5)




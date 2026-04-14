"""
The following code is to control a StellarNet DT2000 Light Source through an Arduino Uno Rev3.
The code to be written to the arduino is commented at the bottom of this script.
"""

from __future__ import print_function
from stellarnet_driver import *
import numpy as np
import serial
import time


class stellarnet_lightsources(object):

    # Instantiate the connection to the Arduino
    # def __init__(self, port='COM7', baud=9600):  # PC
    def __init__(self, port='/dev/ttyACM0', baud=9600): # Ubuntu

        # Store connection to Arduino
        self.conn = serial.Serial(port, baud)

        # Set timeout to be 5 seconds.
        self.conn.timeout = 5  # Seconds

        # Pause to allow connection to form.  1 second fails.
        time.sleep(2)

    # Send a string to the instrument
    def _write(self, command):

        # Send command
        self.conn.write(command.encode())

    # Read data from arduino
    def _read(self):

        # Read
        return self.conn.readline()

    # Check the status of a pin
    def _status(self, pin):

        # Read status on arduino
        self._write('R{}'.format(pin))

        # Read result from serial
        response = self._read()

        # Decode
        status = response.decode()[0] # Either 1 or 0

        if status == '0':
            return False
        elif status == '1':
            return True
        else:
            raise ValueError('Response from spectrometer was not 0 or 1.')

    # Given a pin position for state and control, and desired state, make a state change if needed.
    def _state_switcher(self, state_pin, control_pin, state_required, **kwargs):
        current_state = self._status(state_pin)

        # If no state required, return status
        if state_required == None:
            return current_state

        # Check that state_required is a bool
        if not isinstance(state_required, bool):
            raise ValueError('The state required must be a boolean or None.')

        # Else, perform check for toggle
        if current_state != state_required:
            self._write('P{}'.format(control_pin))
        else:
            pass

    # Control of reflection shutter
    def reflection_shutter(self, state=None):
        return self._state_switcher(state_pin=53, control_pin=45, state_required=state)

    # Control of reflection visible lamp
    def reflection_vis(self, state=None):
        return self._state_switcher(state_pin=51, control_pin=43, state_required=state)

    # Control of reflection UV lamp
    def reflection_uv(self, state=None, wait=True):
        current_state = self._state_switcher(state_pin=49, control_pin=41, state_required=state)

        # if the lamp was turned on:
        if state == True and wait == True:

            while True:

                # Check status of lamp
                if self.reflection_uv() == True:
                    break

                # Wait so not continuously polling.
                time.sleep(0.1)

        return current_state

    # Control of transmission shutter
    def transmission_shutter(self, state=None):
        return self._state_switcher(state_pin=52, control_pin=44, state_required=state)

    # Control of transmission visible lamp
    def transmission_vis(self, state=None):
        return self._state_switcher(state_pin=50, control_pin=42, state_required=state)

    # Control of transmission UV lamp
    def transmission_uv(self, state=None, wait=True):
        current_state = self._state_switcher(state_pin=48, control_pin=40, state_required=state)

        # if the lamp was turned on:
        if state == True and wait == True:

            while True:

                # Check status of lamp
                if self.transmission_uv() == True:
                    break

                # Wait so not continuously polling.
                time.sleep(0.1)

        return current_state

    # Allows for programmatic control of the lamps through one function
    def control(self, lamp=None, func=None, state=None, wait=True):
        """

        :param lamp: Either 'T' or 'R', to indicate the lamp of interest.
        :param func: Either 'vis', 'uv', or 'shutter' to indicate the object of interest.
        :param state: Either None, True, or False.  None returns status.
        :return: None or status if no state given.
        """

        # Perform some tests on the passed arguments to make sure that they make sense.
        if lamp == None or not lamp in ['T', 'R']:
            raise ValueError('lamp must be specified as either T or R')

        if func == None or not func in ['vis', 'uv', 'shutter']:
            raise ValueError('func must be specified as vis, uv, or shutter.')

        if not wait in [True, False]:
            raise ValueError('Wait must be True or False')

        # Get pins from the desired lamp and function
        pins = {
            'T': {
                'vis': {
                    'state_pin': 50,
                    'control_pin': 42
                },
                'uv': {
                    'state_pin': 48,
                    'control_pin': 40
                },
                'shutter': {
                    'state_pin': 52,
                    'control_pin': 44
                }
            },
            'R': {
                'vis': {
                    'state_pin': 51,
                    'control_pin': 43
                },
                'uv': {
                    'state_pin': 39,
                    'control_pin': 41
                },
                'shutter': {
                    'state_pin': 53,
                    'control_pin': 45
                }
            }
        }

        # If the special case where we're turning on the UV lamp and waiting:
        if func == 'uv' and state == True and wait == True:

            # Turn on the lamp
            self._state_switcher(
                state_required=state,
                **pins[lamp][func]
            )

            while True:

                # Read state
                current_state = self._state_switcher(
                    state_required=None,
                    **pins[lamp][func]
                )

                # If the lamp has turned on
                if current_state == True:
                    break

                time.sleep(0.2)


        # If not the special case where we're turning on the UV lamp and waiting:
        else:

            return self._state_switcher(
                state_required=state,
                **pins[lamp][func]
            )

    # Perform a systems check
    def test(self, fast=False):

        print('')
        print('Checking communication with lamps.')
        print('')

        # Don't test UV if fast
        if fast == False:
            lamp_functions = ['vis', 'uv', 'shutter']
        else:
            lamp_functions = ['vis', 'shutter']

        for lamp in ['T', 'R']:
            for func in lamp_functions:
                for state in [False, True, False]:

                    time.sleep(0.5)

                    # Perform the state change
                    print('{:<35}'.format('Setting {} {} to {}...'.format(lamp, func, state)), end='')
                    self.control(lamp=lamp, func=func, state=state)
                    print('[ OK ]')

                    # Ensure that the state change occurred.
                    print('{:<35}'.format('Reading {} {} as {}...'.format(lamp, func, state)), end='')
                    assert self.control(lamp=lamp, func=func) == state
                    print('[ OK ]')


        print('')
        print('#########################')
        print('# Light sources PASSED. #')
        print('#########################')
        return True

class stellarnet_spectrometers(object):

    """
    This code allows for control of the StellarNet spectrometers.
    """

    def __init__(self, reflection_lamp=None, transmission_lamp=None):

        # Store passed lamp controls
        self.reflection_lamp = reflection_lamp
        self.transmission_lamp = transmission_lamp

        # Connect to instrument
        self._connect()

        # Calculate lambda
        self._calculate_lamda()

        # Small sleep to ensure this is all completed.
        # TODO confirm that this is needed.
        time.sleep(2)

    # Connect to the two spectrometers over USB
    def _connect(self):

        # Find a list of instruments connected
        instruments = find_devices()

        # Loop through instruments
        for instrument in instruments:

            # Get instrument ID.
            instrument_id = instrument.get_device_id()

            # Assign instruments based upon their ID.
            if instrument_id == '18082022': # UV-Vis spectrometer
                self.device_0 = instrument
            elif instrument_id == '18083012': # IR spectrometer
                self.device_1 = instrument
            else:
                raise Exception('The instrument connected does not have a recognized ID.')

        # Add as list for easy indexing
        self.devices = [self.device_0, self.device_1]

    # # TODO write
    # def test(self):
    #
    #     print('')
    #     print('Checking communication with spectrometers.')
    #     print('')
    #
    #     # Write tests here
    #
    #     print('#########################')
    #     print('# Spectrometers PASSED. #')
    #     print('#########################')
    #
    #     pass

    # Set the configuration for a specific device, parameter, and value.
    def set_config(self,
                    device=None,
                    parameter=None,
                    value=None):

        # Tests
        if device not in [0, 1]:
            return 'Device number not recognized.  Should be 0 or 1.'

        if parameter not in ['temp_comp', 'x_timing', 'int_time', 'det_type', 'scans_to_avg', 'x_smooth']:
            return 'The parameter was not recognized.'

        if not isinstance(value, int):
            return 'The passed value is not an integer.'

        # Write parameter to instrument
        config = {parameter: value}
        self.devices[device].set_config(**config)

        return True

    # Calculates the lambda values from the instrument-reported x-values
    def _calculate_lamda(self):

        # Get length of data from instrument
        self.device_0_len_data = len(self.device_0.read_spectrum())
        self.device_1_len_data = len(self.device_1.read_spectrum())

        # Calculate lambda values
        self.device_0_lambda = [self.device_0.compute_lambda(i) for i in range(self.device_0_len_data)]
        self.device_1_lambda = [self.device_1.compute_lambda(i) for i in range(self.device_1_len_data)]

    # Read from instrument
    def _read(self):

        self.device_0_raw_data = np.array(self.device_0.read_spectrum())
        self.device_1_raw_data = np.array(self.device_1.read_spectrum())

    # Perform read
    def read(self):

        # Read
        self._read()

        return [self.device_0_raw_data.tolist(), self.device_1_raw_data.tolist()]

    def get_lambda(self):

        self._calculate_lamda()
        return [self.device_0_lambda, self.device_1_lambda]



if __name__ == "__main__":

    # Make connection to lamp
    lightsources = stellarnet_lightsources()
    lightsources.test()

    # Connect to spectrometers
    control = stellarnet_spectrometers()
    print(control.devices)

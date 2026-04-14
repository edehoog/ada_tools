#!/usr/bin/env python
#
#   Copyright 2011 Aaron LaLonde
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.
#

"""

.. moduleauthor:: Aaron LaLonde

Driver for the Omega CN7500 process controller, for communication using the Modbus RTU protocol.

"""

import minimalmodbus
import time
from threading import RLock
import logging

logger = logging.getLogger(__name__)

__author__ = "Aaron LaLonde "
__license__ = "Apache License, Version 2.0"

SETPOINT_MAX = 999.9
"""Default value for maximum allowed setpoint."""

TIME_MAX = 900
"""Default value for maximum allowed step time."""

CONTROL_MODES = {0: 'PID', 1: 'ON/OFF', 2: 'Manual Tuning', 3: 'Program'}
"""Description of the control mode numerical values."""

REGISTER_START = {'setpoint': 8192,
                  'time': 8320,
                  'actualstep': 4160,
                  'cycles': 4176,
                  'linkpattern': 4192}
"""Register address start values for pattern related parameters."""

REGISTER_OFFSET_PER_PATTERN = {'setpoint': 8,
                               'time': 8,
                               'actualstep': 1,
                               'cycles': 1,
                               'linkpattern': 1}
"""Increase in register address value per pattern number (for pattern related parameters)."""

REGISTER_OFFSET_PER_STEP = {'setpoint': 1,
                            'time': 1,
                            'actualstep': 0,
                            'cycles': 0,
                            'linkpattern': 0}
"""Increase in register address value per step number (for pattern related parameters)."""


class OmegaCN7500(minimalmodbus.Instrument):
    """Instrument class for Omega CN7500 process controller.

    Communicates via Modbus RTU protocol (via RS485), using the :mod:`minimalmodbus` Python module.

    This driver is intended to enable control of the OMEGA CN7500 controller from the command line.

    Args:
        * portname (str): port name

            * examples:
            * OS X: '/dev/tty.usbserial'
            * Linux: '/dev/ttyUSB0'
            * Windows: '/com3'

        * slaveaddress (int): slave address in the range 1 to 247 (in decimal)

    The controller can be used to follow predefined temperature programs, called patterns.
    Eight patterns (numbered 0-7) are available, each having eight temperature steps (numbered 0-7).

    Each pattern have these parameters:

    * Temperature for each step (8 parameters)
    * Time for each step (8 parameters)
    * Link to another pattern
    * Number of cycles (repetitions of this pattern)
    * Actual step (which step to stop at)

    Attributes:
        * setpoint_max
            - Defaults to :data:`SETPOINT_MAX`.
        * time_max
            - Defaults to :data:`TIME_MAX`.

    Implemented with these function codes (in decimal):

    ==================  ====================
    Description         Modbus function code
    ==================  ====================
    Read registers      3
    Write one register  6
    Read bits           2
    Write one bit       5
    ==================  ====================

    """

    def __init__(self, portname, slaveaddress, mode="RTU"):
        com_mode = minimalmodbus.MODE_RTU if mode == "RTU" else minimalmodbus.MODE_ASCII
        minimalmodbus.Instrument.__init__(self, portname, slaveaddress, com_mode)
        self.setpoint_max = SETPOINT_MAX
        self.time_max = TIME_MAX
        self.lock = RLock()

    def get_pv(self):
        """Return the process value (PV)."""
        return self.read_register(4096, 1)  # 0x1000

    def get_output1(self):
        """Return the output value for output1 [in %]."""
        return self.read_register(0x1012, 1)

    def run(self, check=True):
        """Put the process controller in run mode."""
        for _ in range(10):
            self.write_bit(2068, 1)
            if check:
                if self.is_running():
                    return
            else:
                return
        raise ValueError(f"FAILED to run OmegaCN7500")

    def stop(self, check=True):
        """Stop the process controller."""
        for _ in range(10):
            self.write_bit(2068, 0)
            if check:
                if not self.is_running():
                    return
            else:
                return
        raise ValueError(f"FAILED to stop OmegaCN7500")

    def is_running(self):
        """Return True if the controller is running."""
        return self.read_bit(2068) == 1

    def is_write_disabled(self):
        return self.read_bit(2064) == 0

    def get_setpoint(self):
        """Return the setpoint value (float)."""
        return self.read_register(4097, 1)

    def set_setpoint(self, setpointvalue):
        """Set the setpoint.

        Args:
            setpointvalue (float): Setpoint [most often in degrees]

        """
        _checkSetpointValue(setpointvalue, self.setpoint_max)
        setpointvalue = round(setpointvalue, 1)  # otherwise it will be truncated
        self.write_register(4097, setpointvalue, number_of_decimals=1)

    def get_control_cycle(self, group=1):
        """Get the 1st or 2nd group of Heating/Cooling control cycle.

        Args:
            group (int): 1 or 2 for 1st or 2nd group

        """
        if group == 1:
            return self.read_register(0x1007)
        elif group == 2:
            return self.read_register(0x1008)
        else:
            raise ValueError(f"group must be 1 or 2")

    def set_control_cycle(self, value, group=1):
        """Set the 1st or 2nd group of Heating/Cooling control cycle.

        Args:
            value (int): 0 ~ 99, 0:0.5 sec
            group (int): 1 or 2 for 1st or 2nd group

        """
        minimalmodbus._check_numerical(inputvalue=value, minvalue=0, maxvalue=99)
        if group == 1:
            self.write_register(0x1007, value, number_of_decimals=0)
        elif group == 2:
            self.write_register(0x1008, value, number_of_decimals=0)
        else:
            raise ValueError(f"group must be 1 or 2")

    def get_hysteresis(self, group=1):
        """Get the hysteresis setting value of the 1st or 2nd output group.

        Args:
            group (int): 1 or 2 for 1st or 2nd group

        """
        if group == 1:
            return self.read_register(0x1010)
        elif group == 2:
            return self.read_register(0x1011)
        else:
            raise ValueError(f"group must be 1 or 2")

    def set_hysteresis(self, value, group=1):
        """Get the hysteresis setting value of the 1st or 2nd output group.

        Args:
            value (int): 0 ~ 9999
            group (int): 1 or 2 for 1st or 2nd group

        """
        minimalmodbus._check_numerical(inputvalue=value, minvalue=0, maxvalue=9999)
        if group == 1:
            self.write_register(0x1010, value, number_of_decimals=0)
        elif group == 2:
            self.write_register(0x1011, value, number_of_decimals=0)
        else:
            raise ValueError(f"group must be 1 or 2")

    def set_proportional_value(self, value):
        """Sets the proportional value.

        Args:
            value (float): unitless, equal to 100/Kp

        """
        minimalmodbus._check_numerical(inputvalue=value, minvalue=0.1, maxvalue=999.9)
        self.write_register(4105, value, number_of_decimals=1)  # register 5005 = 1009H

    def get_proportional_value(self):
        """Return the setpoint value (float)."""
        return self.read_register(4105, 1)

    def set_integral_value(self, value):
        """Set the integral value.

        Args:
            value (float): seconds

        """
        minimalmodbus._check_numerical(inputvalue=value, minvalue=0, maxvalue=9999)
        self.write_register(4106, value, number_of_decimals=0)  # register 5006 = 100AH

    def get_integral_value(self):
        """Return the setpoint value (float)."""
        return self.read_register(4106)

    def set_derivative_value(self, value):
        """Set the derivative value.

        Args:
            value (float): seconds

        """
        minimalmodbus._check_numerical(inputvalue=value, minvalue=0, maxvalue=9999)
        self.write_register(4107, value, number_of_decimals=0)  # register 5007 = 100BH

    def get_derivative_value(self):
        """Return the setpoint value (float)."""
        return self.read_register(4107)

    # DOESNT WORK - CALLING THIS WILL RETURN ERROR, HOWEVER THE VALUE IS STILL ACCEPTED
    def set_pid_parameters_profile(self, profile_number: int):
        """Set the PID parameters profile #.

        Args:
            profile_number (int): 0-3 are custom set profiles, and 4 is auto-tune
        """
        # minimalmodbus._check_int(inputvalue=profile_number, minvalue=0, maxvalue=4)
        # self.write_register(4124, profile_number, number_of_decimals=0)
        while True:
            try:
                minimalmodbus._check_int(inputvalue=profile_number, minvalue=0, maxvalue=4)
                self.write_register(4124, profile_number)
                logger.debug("PID profile successfully set.")
                if not self.close_port_after_each_call:
                    self.serial.close()
                time.sleep(0.5)
                if not self.close_port_after_each_call:
                    self.serial.open()  # Re-establish connection
                return  # No errors, command successful
            except IOError:  # This command is known to cause intermittent and/or leading errors in communication
                logger.debug("Error encountered setting PID profile. Reattempting in 0.5 seconds.")
                if not self.close_port_after_each_call:
                    self.serial.close()
                time.sleep(0.5)
                if not self.close_port_after_each_call:
                    self.serial.open()  # Re-establish connection
                continue  # Retry

    def get_pid_parameters_profile(self):
        """Set the PID parameters profile #."""
        return self.read_register(4124, 0)

    def get_autotune_mode(self):
        """Reads the current autotune setting.
        Returns: 0 (OFF) or 1 (ON)
        """
        return self.read_bit(2067)

    def set_autotune(self, profile_number: int):
        """Set the PID profile #.

        Args:
            profile_number (int): 0 OFF 1 ON
        """
        # minimalmodbus._check_int(inputvalue=profile_number, minvalue=0, maxvalue=1)
        while not self.is_running():
            self.run()  # Guard: autotune messes communications if not running
        self.write_bit(2067, profile_number)

    def set_pid_setpoint(self, value):
        """Set the PID setpoint number for saved profiles"""
        minimalmodbus._check_numerical(inputvalue=value, minvalue=0, maxvalue=999)
        self.write_register(4125, value, number_of_decimals=1)

    ## Control Mode

    def get_control_mode(self):
        """Get the name of the current operation mode.

        Returns:
            A string decribing the controlmode.

        The returned string is one of the items in :data:`CONTROL_MODES`.
        """
        mode_value = self.read_register(4101)

        try:
            return CONTROL_MODES[mode_value]
        except KeyError:
            raise ValueError('Could not parse the control mode value: {0}. Allowed values are: {1}'.format(
                repr(mode_value), repr(list(CONTROL_MODES.keys()))))  # To comply with both Python2 and Python3

    def set_control_mode(self, modevalue):
        """Set the control method using the corresponding integer value.

        Args:
            modevalue(int): 0-3

        The modevalue is one of the keys in :data:`CONTROL_MODES`.
        """
        minimalmodbus._check_int(modevalue, minvalue=0, maxvalue=3, description='control mode')
        self.write_register(4101, modevalue)

    def get_start_pattern_no(self):
        """Return the starting pattern number (int)."""
        return self.read_register(4144, 0)

    def set_start_pattern_no(self, patternnumber):
        """Set the starting pattern number.

        Args:
            patternnumber (integer): 0-7
        """
        _checkPatternNumber(patternnumber)
        self.write_register(4144, patternnumber, 0)

    def get_pattern_step_setpoint(self, patternnumber, stepnumber):
        """Get the setpoint value for a step.

        Args:
            * patternnumber (integer): 0-7
            * stepnumber (integer): 0-7

        Returns:
            The setpoint value (float).

        """
        _checkPatternNumber(patternnumber)
        _checkStepNumber(stepnumber)

        address = _calculateRegisterAddress('setpoint', patternnumber, stepnumber)
        return self.read_register(address, 1)

    def set_pattern_step_setpoint(self, patternnumber, stepnumber, setpointvalue):
        """Set the setpoint value for a step.

        Args:
            * patternnumber (integer): 0-7
            * stepnumber (integer): 0-7
            * setpointvalue (float): Setpoint value
        """
        _checkPatternNumber(patternnumber)
        _checkStepNumber(stepnumber)
        _checkSetpointValue(setpointvalue, self.setpoint_max)

        address = _calculateRegisterAddress('setpoint', patternnumber, stepnumber)
        self.write_register(address, setpointvalue, 1)

    def get_pattern_step_time(self, patternnumber, stepnumber):
        """Get the step time.

        Args:
            * patternnumber (integer): 0-7
            * stepnumber (integer): 0-7

        Returns:
            The step time (int??).

        """
        _checkPatternNumber(patternnumber)
        _checkStepNumber(stepnumber)

        address = _calculateRegisterAddress('time', patternnumber, stepnumber)
        return self.read_register(address, 0)

    def set_pattern_step_time(self, patternnumber, stepnumber, timevalue):
        """Set the step time.

        Args:
            * patternnumber (integer): 0-7
            * stepnumber (integer): 0-7
            * timevalue (integer??): 0-900
        """
        _checkPatternNumber(patternnumber)
        _checkStepNumber(stepnumber)
        _checkTimeValue(timevalue, self.time_max)

        address = _calculateRegisterAddress('time', patternnumber, stepnumber)
        self.write_register(address, timevalue, 0)

    def get_pattern_actual_step(self, patternnumber):
        """Get the 'actual step' parameter for a given pattern.

        Args:
            patternnumber (integer): 0-7

        Returns:
            The 'actual step' parameter (int).

        """
        _checkPatternNumber(patternnumber)

        address = _calculateRegisterAddress('actualstep', patternnumber)
        return self.read_register(address, 0)

    def set_pattern_actual_step(self, patternnumber, value):
        """Set the 'actual step' parameter for a given pattern.

        Args:
            * patternnumber (integer): 0-7
            * value (integer): 0-7
        """
        _checkPatternNumber(patternnumber)
        _checkStepNumber(value)

        address = _calculateRegisterAddress('actualstep', patternnumber)
        self.write_register(address, value, 0)

    def get_pattern_additional_cycles(self, patternnumber):
        """Get the number of additional cycles for a given pattern.

        Args:
            patternnumber (integer): 0-7

        Returns:
            The number of additional cycles (int).

        """
        _checkPatternNumber(patternnumber)

        address = _calculateRegisterAddress('cycles', patternnumber)
        return self.read_register(address)

    def set_pattern_additional_cycles(self, patternnumber, value):
        """Set the number of additional cycles for a given pattern.

        Args:
            * patternnumber (integer): 0-7
            * value (integer): 0-99
        """
        _checkPatternNumber(patternnumber)
        minimalmodbus._check_int(value, minvalue=0, maxvalue=99, description='number of additional cycles')

        address = _calculateRegisterAddress('cycles', patternnumber)
        self.write_register(address, value, 0)

    def get_pattern_link_topattern(self, patternnumber):
        """Get the 'linked pattern' value for a given pattern.

        Args:
            patternnumber (integer): From 0-7

        Returns:
            The 'linked pattern' value (int).
        """
        _checkPatternNumber(patternnumber)

        address = _calculateRegisterAddress('linkpattern', patternnumber)
        return self.read_register(address)

    def set_pattern_link_topattern(self, patternnumber, value):
        """Set the 'linked pattern' value for a given pattern.

        Args:
            * patternnumber (integer): 0-7
            * value (integer): 0-8. A value=8 sets the link parameter to OFF.
        """
        _checkPatternNumber(patternnumber)
        minimalmodbus._check_int(value, minvalue=0, maxvalue=8, description='linked pattern value')

        address = _calculateRegisterAddress('linkpattern', patternnumber)
        self.write_register(address, value, 0)

    def get_all_pattern_variables(self, patternnumber):
        """Get all variables for a given pattern at one time.

        Args:
            patternnumber (integer): 0-7

        Returns:
            A descriptive multiline string.

        """
        _checkPatternNumber(patternnumber)

        outputstring = ''
        for stepnumber in range(8):
            outputstring += 'SP{0}: {1}  Time{0}: {2}\n'.format(stepnumber,
                                                                self.get_pattern_step_setpoint(patternnumber, stepnumber),
                                                                self.get_pattern_step_time(patternnumber, stepnumber))

        outputstring += 'Actual step:        {0}\n'.format(self.get_pattern_actual_step(patternnumber))
        outputstring += 'Additional cycles:  {0}\n'.format(self.get_pattern_additional_cycles(patternnumber))
        outputstring += 'Linked pattern:     {0}\n'.format(self.get_pattern_link_topattern(patternnumber))

        return outputstring

    def set_all_pattern_variables(self, patternnumber,
                                  sp0, ti0, sp1, ti1, sp2, ti2, sp3, ti3, sp4, ti4, sp5, ti5, sp6, ti6, sp7, ti7,
                                  actual_step, additional_cycles, link_pattern):
        """Set all variables for a given pattern at one time.

        Args:
            * patternnumber (integer): 0-7
            * sp[*n*] (float): setpoint value for step *n*
            * ti[*n*] (integer??): step time for step *n*, 0-900
            * actual_step (int): ?
            * additional_cycles(int): ?
            * link_pattern(int): ?

        """
        _checkPatternNumber(patternnumber)

        self.set_pattern_step_setpoint(patternnumber, 0, sp0)
        self.set_pattern_step_setpoint(patternnumber, 1, sp1)
        self.set_pattern_step_setpoint(patternnumber, 2, sp2)
        self.set_pattern_step_setpoint(patternnumber, 3, sp3)
        self.set_pattern_step_setpoint(patternnumber, 4, sp4)
        self.set_pattern_step_setpoint(patternnumber, 5, sp5)
        self.set_pattern_step_setpoint(patternnumber, 6, sp6)
        self.set_pattern_step_setpoint(patternnumber, 7, sp7)
        self.set_pattern_step_time(patternnumber, 0, ti0)
        self.set_pattern_step_time(patternnumber, 1, ti1)
        self.set_pattern_step_time(patternnumber, 2, ti2)
        self.set_pattern_step_time(patternnumber, 3, ti3)
        self.set_pattern_step_time(patternnumber, 4, ti4)
        self.set_pattern_step_time(patternnumber, 5, ti5)
        self.set_pattern_step_time(patternnumber, 6, ti6)
        self.set_pattern_step_time(patternnumber, 7, ti7)
        self.set_pattern_additional_cycles(patternnumber, additional_cycles)
        self.set_pattern_link_topattern(patternnumber, link_pattern)
        self.set_pattern_actual_step(patternnumber, actual_step)


def _checkPatternNumber(patternnumber):
    """Check that the given patternnumber is valid.

    Args:
        * patternnumber (int): The patternnumber to be checked.

    Raises:
        TypeError, ValueError

    """
    minimalmodbus._check_int(patternnumber, minvalue=0, maxvalue=7, description='pattern number')


def _checkStepNumber(stepnumber):
    """Check that the given  stepumber is valid.

    Args:
        * stepnumber (int): The stepnumber to be checked.

    Raises:
        TypeError, ValueError

    """
    minimalmodbus._check_int(stepnumber, minvalue=0, maxvalue=7, description='step number')


def _checkSetpointValue(setpointvalue, maxvalue):
    """Check that the given setpointvalue is valid.

    Args:
        * setpointvalue (numerical): The setpoint value to be checked. Must be positive.
        * maxvalue (numerical): Upper limit for setpoint value. Must be positive.

    Raises:
        TypeError, ValueError

    """
    if maxvalue is None:
        raise TypeError('The maxvalue (for the setpoint) must not be None!')
    minimalmodbus._check_numerical(setpointvalue, minvalue=0, maxvalue=maxvalue, description='setpoint value')


def _checkTimeValue(timevalue, maxvalue):
    """Check that the given timevalue is valid.

    Args:
        * timevalue (numerical): The time value to be checked. Must be positive.
        * maxvalue (numerical): Upper limit for time value. Must be positive.

    Raises:
        TypeError, ValueError

    """
    if maxvalue is None:
        raise TypeError('The maxvalue (for the time value) must not be None!')
    minimalmodbus._check_numerical(timevalue, minvalue=0, maxvalue=maxvalue, description='time value')


def _calculateRegisterAddress(registertype, patternnumber, stepnumber=None):
    """Calculate the register address for pattern related parameters.

    Args:
        * registertype (string): The type of parameter, for example 'cycles'.
          Allowed are the keys from :data:`REGISTER_START`.
        * patternnumber (int): The pattern number.
        * stepnumber (int): The step number. Use None if it not should affect the calculation.

    Returns:
        The register address (int).

    Raises:
        TypeError, ValueError

    """
    if stepnumber is None:
        stepnumber = 0

    # Argument checking
    _checkPatternNumber(patternnumber)
    _checkStepNumber(stepnumber)

    if not registertype in list(REGISTER_START.keys()):  # To comply with both Python2 and Python3
        raise ValueError('Wrong register type: {0}. Allowed values: {1}'.format(
            repr(registertype), repr(list(REGISTER_START.keys()))))

    # Calculate register address
    address = REGISTER_START[registertype] + \
              patternnumber * REGISTER_OFFSET_PER_PATTERN[registertype] + \
              stepnumber * REGISTER_OFFSET_PER_STEP[registertype]

    return address


########################
## Testing the module ##
########################

if __name__ == '__main__':
    minimalmodbus._print_out('TESTING OMEGA CN7500 MODBUS MODULE')

    PORTNAME = '/dev/tty.usbserial-FTFO1057'
    ADDRESS = 10

    minimalmodbus._print_out('Port: ' + str(PORTNAME) + ', Address: ' + str(ADDRESS))

    instr = OmegaCN7500(PORTNAME, ADDRESS)

    minimalmodbus._print_out('Control:                {0}'.format(instr.get_control_mode()))
    minimalmodbus._print_out('SP:                     {0}'.format(instr.get_setpoint()))
    minimalmodbus._print_out('PV:                     {0}'.format(instr.get_pv()))
    minimalmodbus._print_out('OP1:                    {0}'.format(instr.get_output1()))
    minimalmodbus._print_out('Is running:             {0}'.format(instr.is_running()))
    minimalmodbus._print_out('Start pattern:          {0}'.format(instr.get_start_pattern_no()))

    minimalmodbus._print_out('DONE!')


import datetime
import warnings
import json
import os
import shutil
import logging
import time
from pathlib import Path

from ada_tools.stellarnet.stellarnet_request import stellarnet_request
from ada_tools.stellarnet.rotary_shutter import RotaryShutter
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd
from scipy.signal import savgol_filter
from scipy.interpolate import interp1d


logger = logging.getLogger(__name__)

# Setup
plt.ioff()
warnings.filterwarnings(action="ignore", module="scipy", message="^internal gelsd")
pd.set_option('display.width', 1000)
pd.set_option('display.max_columns', 500)
pd.set_option('display.max_rows', 10)


class Stellarnet:

    def __init__(self, arduino, enabled=True, test_mode=False, use_deck_shutter=True, reflection_file='20191128_DRLI_aluminum_reflection_standard_50_nm.csv'):

        self.logger = logger.getChild(self.__class__.__name__)

        self.enabled = enabled
        self.test_mode = test_mode
        self.use_deck_shutter = use_deck_shutter

        # the reflection file to use from the references folder
        self.reflection_file = reflection_file

        # Instantiate the rotary shutter for the reflection measurements
        self.rotary_shutter = RotaryShutter(arduino=arduino, axis=-1 if not use_deck_shutter else 0)

        # If enabled:
        if enabled and not test_mode:

            self.meta = {}
            self.datetime_format = '%d-%m-%Y-%H-%M-%S-%f'
            self.meta['Class init timestamp'] = self.get_timestamp()
            self.meta['Test performed'] = False

            self.start_point = 210
            self.crossover_point = 900
            self.spectrometer_sat_level = 2 ** 16
            self.spectrometer_target_max = 0.95
            self.spectrometer_target_min = 0.80
            self.smooth = True
            self.smoothing = 30
            self.settling_time = 1

            # Log
            self.meta['Spectra crossover point (nm)'] = self.crossover_point
            self.meta['Spectrometer max signal'] = self.spectrometer_target_max
            self.meta['Spectrometer min signal'] = self.spectrometer_target_min
            self.meta['Spectrometer sat level'] = self.spectrometer_sat_level

            self.time_log = time.time()

            self.scans_to_avg_default = 50
            self.scans_to_avg_current = None
            self.meta['scans_to_avg default'] = self.scans_to_avg_default
            self.del_plots = []

            # Connect to Stellarnet server.
            self.logger.info('Connecting to Stellarnet server...')
            self.request = stellarnet_request()

            # Ping with a GET request
            self.logger.info('Pinging server with GET request...')
            self.request.ping_server()

            self.logger.info('Getting lambda values...')
            self._get_x_axes_from_spectrometers()

            # Determine crossover
            self.logger.info('Measuring crossover point...')
            self._determine_xaxis_crossover_coordinates()
            self._determine_x_axis_from_crossover()

            # Baseline status
            self.transmission_baseline_status = False
            self.reflection_baseline_status = False
            self.reflection_baseline_time = 0
            self.transmission_baseline_time = 0

            # Spectrometer integration times
            self.integration_times = {
                'device_0_transmission_rate': 5,
                'device_0_reflection_rate': 5,
                # 'device_1_transmission_rate': 1,
                'device_1_reflection_rate': 3,
                'device_0_transmission': 220,
                'device_0_transmission_initial': 220,
                # 'device_0_reflection': 400,

                # 'device_1_transmission': 150,
                # 'device_1_reflection': 10,
                'device_1_reflection': 49,  # For high gain
                'device_1_reflection_initial': 49,
                'device_0_reflection': 600,  # For high gain
                'device_0_reflection_initial': 600,
                'device_1_transmission_rate': 1,  # For high gain
                'device_1_transmission': 12,  # For high gain
                'device_1_transmission_initial': 12,
            }

            self.logger.info('Spectrometer server initiated.')

            self.blinker = True

            # Set as not calibrated
            self.calib_status = {
                'device_0_transmission_calib': False,
                'device_0_reflection_calib': False,
                'device_1_transmission_calib': False,
                'device_1_reflection_calib': False,
            }

            self.reflection_baseline_dark_status = False
            self.reflection_baseline_bright_status = False

            # enable lamps in the init
            self.warmup(wait=False)

    def _quiet(called_function, *args, **kwargs):
        def executor( self, *args, **kwargs):
            # Check if quiet mode is enabled.
            if not self.enabled:
                self.logger.info('Silencing stellarnet call.')
                return
            else:
                called_function(self, *args, **kwargs)
        return executor

    @_quiet
    def test(self, fast=True):
        """
        Tests the lamps to ensure that we can control them.

        :param fast: If true, skips UV for long warmup time.
        :return: None
        """

        self.logger.info('Testing lamps')

        # Don't test UV if fast
        if fast == True:
            lamp_functions = ['vis', 'shutter']
        else:
            lamp_functions = ['vis', 'uv', 'shutter']

        for lamp in ['T', 'R']:
            for func in lamp_functions:
                for state in [False, True, False]:

                    # Perform the state change
                    self.logger.info(f'Setting {lamp} {func} to {state}...')
                    self.request.lamp(lamp=lamp, func=func, state=state)

        self.logger.info('Lamp test PASSED')

        self.meta['Test performed'] = True

    def _get_x_axes_from_spectrometers(self):
        """
        Get the discrete x data points from the spectrometer instruments
        :return: None
        """
        # Set the scans to average to be 1
        self.scans_to_average(scans=1)

        # Read lambda
        self.lambda_data = self.request.read_lambda()

        # Reset to default scans to average
        self.scans_to_average()

    def _determine_xaxis_crossover_coordinates(self):
        """
        Determine the points at which the two spectrometer datasets should be
        cropped so that they can be merged.
        :return: None
        """

        # Determine crossover in device 0
        for count, data in enumerate(self.lambda_data[0]):
            if data > self.crossover_point:
                self.device_0_crossover = count
                self.device_0_crossover_data = data
                break

        # Determine crossover in device 0
        for count, data in enumerate(self.lambda_data[1]):
            if data > self.crossover_point:
                self.device_1_crossover = count
                self.device_1_crossover_data = data
                break

        # Ensure that there's no overlap between the two spectra data.
        # If does overlap:
        if self.device_0_crossover_data > self.device_1_crossover_data:

            # Increment by one
            self.device_1_crossover = self.device_1_crossover + 1

    def _determine_x_axis_from_crossover(self):
        """
        Create the new x-axis from the cropped data.
        :return: None
        """

        self.data_x_list_device_0 = self.lambda_data[0][0:self.device_0_crossover]
        self.data_x_list_device_1 = self.lambda_data[1][self.device_1_crossover:]
        self.data_x_list = self.data_x_list_device_0 + self.data_x_list_device_1
        self.data_x = np.array(self.data_x_list)

        # Create dataframes to start storing data in.
        self.T_data = pd.DataFrame(data={'x_(nm)': self.data_x})
        self.R_data = pd.DataFrame(data={'x_(nm)': self.data_x})

    def _get_timestamp_as_string(self):
        """
        Returns the current time as a string.
        :return: string: time.
        """

        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @_quiet
    def perform_baseline(self, mode=None):

        if self.test_mode:
            return

        if mode == 'transmission':
            self._perform_baseline_transmission()
            self.meta['Baseline transmission timestamp'] = self.get_timestamp()
        elif mode == 'reflection':
            self._perform_baseline_reflection()
            self.meta['Baseline reflection timestamp'] = self.get_timestamp()
        else:
            raise ValueError("mode must be 'transmission' or 'reflection'.")

    def _perform_baseline_transmission(self):
        """
        Complete and store the transmission baseline.  This should be performed
        with no sample in the beam path.
        :return: None.
        """

        self.logger.info('Measuring transmission baseline')

        # Turn on all the lamp, and close shutter
        self.set_mode(mode='transmission')
        self.request.lamp(lamp='T', func='shutter', state=False)
        if self.use_deck_shutter:
            self.rotary_shutter.block_beam()

        # Record dark spectra
        self.logger.info('Recording transmission dark spectra...')
        time.sleep(1)
        self._get_spectra_from_spectrometers()
        self.T_data['baseline_dark'] = self.data_y
        # self.baseline_data_T_dark = self.data_y

        # Turn on the light
        self.request.lamp(lamp='T', func='shutter', state=True)
        if self.use_deck_shutter:
            self.rotary_shutter.unblock_beam()

        # Record light spectra
        self.logger.info('Recording transmission bright spectra...')
        time.sleep(1)
        self._get_spectra_from_spectrometers()
        self.T_data['baseline_light'] = self.data_y
        # self.baseline_data_T_light = self.data_y

        # Smooth the baseline
        self.T_data['baseline_dark_smoothed'] = self._smooth(self.T_data['baseline_dark'])
        self.T_data['baseline_light_smoothed'] = self._smooth(self.T_data['baseline_light'])

        # Set calib status to true
        self.transmission_baseline_status = True
        self.transmission_baseline_time = self._get_timestamp_as_string()

        self.logger.info('Transmission baseline complete.')

    def _perform_baseline_reflection(self,):
        """
        Perform and store a reflection baseline.  This should be done with a
        known mirror in the beam path.
        :param standard: string, name of mirror used.
        :return: None.
        """

        self.perform_reflection_baseline_dark()

        self.perform_reflection_baseline_bright()

        self.calculate_reflection_baseline()

    def perform_reflection_baseline_dark(self):

        self.logger.info('Measuring reflection baseline dark')

        # Turn on all the lamp, and close shutter
        self.set_mode(mode='reflection')
        self.request.lamp(lamp='R', func='shutter', state=False)

        # Record dark spectra
        self.logger.info('Recording reflection dark spectra...')

        time_to_sleep_before_calibrating = 1 + self.integration_times[
            'device_0_reflection'] / 1000 * self.scans_to_avg_current  # wait for longer than integration + averaging time window to avoid any possible influence of shutter state change on calibration
        time.sleep(time_to_sleep_before_calibrating)
        self._get_spectra_from_spectrometers()
        self.R_data['baseline_dark'] = self.data_y

        # Mark complete.  If other half of baseline complete, perform baseline math.
        self.reflection_baseline_dark_status = True
        if self.reflection_baseline_bright_status:
            self.calculate_reflection_baseline()

    def perform_reflection_baseline_bright(self):

        self.set_mode(mode='reflection')

        # Record light spectra
        self.logger.info('Recording reflection bright spectra...')
        time_to_sleep_before_calibrating = 1 + self.integration_times[
            'device_0_reflection'] / 1000 * self.scans_to_avg_current  # wait for longer than integration + averaging time window to avoid any possible influence of shutter state change on calibration
        time.sleep(time_to_sleep_before_calibrating)
        self._get_spectra_from_spectrometers()
        self.R_data['baseline_light'] = self.data_y

        # Mark complete.  If other half of baseline complete, perform baseline math.
        self.reflection_baseline_bright_status = True
        if self.reflection_baseline_dark_status:
            self.calculate_reflection_baseline()

    def calculate_reflection_baseline(self):

        # Form the function for the standard
        self.logger.debug('Performing calibration math...')
        reflection_reference_function = self._reflection_standard_interpolator()

        # Store known mirror  # y <- f(x)
        self.R_data['baseline_mirror'] = reflection_reference_function(self.R_data['x_(nm)'])

        # Form the calibration  # Spectra / f(y1)-f(y0)
        self.R_data['baseline_calibration'] = self.R_data['baseline_mirror'] / (
                    self.R_data['baseline_light'] - self.R_data['baseline_dark'])

        # Smooth the baseline
        self.R_data['baseline_dark_smoothed'] = self._smooth(self.R_data['baseline_dark'])
        self.R_data['baseline_light_smoothed'] = self._smooth(self.R_data['baseline_light'])

        # Set calib status to true
        self.reflection_baseline_status = True
        self.reflection_baseline_time = self._get_timestamp_as_string()

        self.logger.debug('Reflection baseline complete.')

    def _reflection_standard_interpolator(self):
        """
        Convert the distrete known data points for the mirror into a continuous
        function that can be used to baseline the reflection data.
        :param standard: Name of mirror used.
        :return: None.
        """

        # just in case no csv added
        if not self.reflection_file.endswith('.csv'):
            self.reflection_file += '.csv'

        # check it exists
        path = os.path.join(os.path.dirname(__file__), 'reflection_references', self.reflection_file)
        if not os.path.exists(path):
            raise ValueError(f'{path} does not exist.')

        # Read in the csv to a dataframe
        self.meta['Reflection standard used'] = self.reflection_file
        standard_mirror = pd.read_csv(path)

        # Fit a smoothing spline
        spline = interp1d(
            standard_mirror['wavelength (nm)'],
            standard_mirror['reflection'],
        )

        # Return function
        return spline

    def _get_spectra_from_spectrometers(self):
        """
        Performs a data fetch from the spectrometers.
        :return: None.
        """

        # Get the current data from the control server
        self.spectra_data = self.request.read_spectra()
        self.meta['Spectra timestamp'] = self.get_timestamp()

        # Store the cropped x data
        self.data_y_list_device_0 = self.spectra_data[0][0:self.device_0_crossover]
        self.data_y_list_device_1 = self.spectra_data[1][self.device_1_crossover:]
        self.data_y_list = [self.data_y_list_device_0, self.data_y_list_device_1]
        self.data_y = np.array(self.data_y_list_device_0 + self.data_y_list_device_1)

    def get_transmission(self, set_lights=True):
        """
        Get and record the transmission spectra.
        :return: None.
        """

        # Set the lights
        if set_lights:
            self.set_mode(mode='transmission')
            time.sleep(self.settling_time)

        # Get the spectra
        self._get_spectra_from_spectrometers()

        # Record raw spectra
        self.T_data['raw_signal'] = self.data_y

        # Perform baseline correction
        self.T_data['calibrated_signal'] = (self.T_data['raw_signal'] - self.T_data['baseline_dark']) / \
                                           (self.T_data['baseline_light'] - self.T_data['baseline_dark'])

        # Smooth the data
        self.T_data['calibrated_signal_smoothed'] = self._smooth(self.T_data['calibrated_signal'])
        self.T_data['raw_signal_smoothed'] = self._smooth(self.T_data['raw_signal'])

    def get_reflection(self, set_lights=True):
        """
        Get and record the reflection spectra.
        :return: None.
        """

        # Set the lights
        if set_lights:
            self.set_mode(mode='reflection')
            time.sleep(self.settling_time)

        # Get the spectra
        self._get_spectra_from_spectrometers()

        # Record raw spectra
        self.R_data['raw_signal'] = self.data_y

        # If the transmission baseline has been recorded:
        self.R_data['calibrated_signal'] = (self.R_data['raw_signal'] - self.R_data['baseline_dark']) * self.R_data['baseline_calibration']

        # Smooth the data
        self.R_data['calibrated_signal_smoothed'] = self._smooth(self.R_data['calibrated_signal'])
        self.R_data['raw_signal_smoothed'] = self._smooth(self.R_data['raw_signal'])

    def _smooth(self, data=None):
        """
        Use a general smoother to smooth out a single passed array.
        :param data: list or array to smooth.
        :return: Smoothed array.
        """

        return savgol_filter(data, 51, 3)

    def set_lights(self, mode=None):
        """
        Set lights to specific mode.
        :param mode: Should be either 'transmission' or 'reflection'.
        :return: None.
        """

        if mode == 'transmission':
            self.lamps(lamp='T', func='uv', state=True)
            self.lamps(lamp='T', func='vis', state=True)
            self.lamps(lamp='T', func='shutter', state=True)
            self.lamps(lamp='R', func='shutter', state=False)
        elif mode == 'reflection':
            self.lamps(lamp='R', func='uv', state=True)
            self.lamps(lamp='R', func='vis', state=True)
            self.lamps(lamp='R', func='shutter', state=True)
            self.lamps(lamp='T', func='shutter', state=False)
        else:
            raise ValueError('Mode must be "transmission" or "reflection".')

    def complete_power_down(self):
        self.logger.info(f"STELLARNET: powering down lamps...")
        if self.test_mode:
            return

        for lamp in ['T', 'R']:
            for func in ['uv', 'vis', 'shutter']:
                self.lamps(lamp=lamp, func=func, state=False)

    def warmup(self, wait=True, warmup_time=120):
        self.logger.info(f"STELLARNET: powering on lamps...")
        # Turn on the lamps
        self.lamps(lamp='T', func='shutter', state=False)
        self.lamps(lamp='R', func='shutter', state=False)
        self.lamps(lamp='T', func='uv', state=True)
        self.lamps(lamp='T', func='vis', state=True)
        self.lamps(lamp='R', func='uv', state=True)
        self.lamps(lamp='R', func='vis', state=True)
        # Sleep for warmup
        if wait:
            self.logger.info(f"STELLARNET: warming up lamps for {warmup_time} s")
            time.sleep(warmup_time)

    def measure_saturation(self, device, saturation_wavelength=550):
        # Get the spectra from the instruments
        self._get_spectra_from_spectrometers()

        # if setting the gain for the UV-Vis spectrometer, truncate the data to avoid the deuterium alpha line
        if device == 0:
            if saturation_wavelength is None:
                upper_wavelength_to_consider_nm = self.crossover_point
            else:
                upper_wavelength_to_consider_nm = saturation_wavelength  # nm

            # Define range from wavelength upperbound
            upper_wavelength_to_consider_index = np.argmin(np.abs(np.array(self.data_x_list) - upper_wavelength_to_consider_nm))

            # Truncate data
            truncated_y_data_list = self.data_y_list[device][0:upper_wavelength_to_consider_index]

            # Get the max val from the truncated data.
            max_val = max(truncated_y_data_list)

        # If not truncating the data
        else:

            # Get the max val
            max_val = max(self.data_y_list[device])

        # Calculate the spectrometer saturation level
        current_sat_level = max_val / self.spectrometer_sat_level
        self.logger.debug(f'Saturation: {round(current_sat_level * 100, 3)} %')
        return current_sat_level

    def perform_calibration(self, mode=None, saturation_wavelength=550):
        """
        Set the sensitivity of the two spectrometers for the current setup.
        :return: None.
        """

        # If in test mode, pass
        if self.test_mode:
            if mode == 'reflection':
                time.sleep(20)
            return

        # Test
        if mode not in ['transmission', 'reflection']:
            raise ValueError("mode must be 'transmission' or 'reflection'")

        self.logger.debug(f'Starting {mode} calibration')

        # Change spectrometer lights
        self.set_mode(mode=mode)

        # Set scans average to 1
        self.scans_to_average(scans=1)

        # Set target counts
        # self.target_count = self.spectrometer_sat_level * self.spectrometer_target

        for device in [0, 1]:

            # While uncalibrated
            while True:

                # Set spectrometers to new initial integration time.  If the
                # calibration has previously been performed, this will be the starting point.
                current_int_time = self.integration_times[f'device_{device}_{mode}']

                # Raise warning if the integration time gets unreasonably high
                if current_int_time > 800:
                    warnings.warn('Warning: the integration time is over 800.  This is likely because there is no light '
                                  'coming into the spectrometer.  realign the spectrometer, and rethink your life.  '
                                  'Breaking search.')

                    # Reset current int time and start loop again.
                    self.integration_times[f'device_{device}_{mode}'] = self.integration_times[f'device_{device}_{mode}_initial']
                    continue

                # Set the new integration time to the instrument
                self.logger.debug(f'Setting device {device} to {current_int_time}')
                self.request.set_param(device=device, parameter='int_time', value=current_int_time)

                # Allow the new integration time to stabilize on the instrument.
                time.sleep(0.5)

                # Get the spectra from the instruments
                self._get_spectra_from_spectrometers()

                # if setting the gain for the UV-Vis spectrometer, truncate the data to avoid the deuterium alpha line
                if device == 0:
                    if saturation_wavelength is None:
                        upper_wavelength_to_consider_nm = self.crossover_point
                    else:
                        upper_wavelength_to_consider_nm = saturation_wavelength  # nm

                    # Define range from wavelength upperbound
                    upper_wavelength_to_consider_index = np.argmin(np.abs(np.array(self.data_x_list) - upper_wavelength_to_consider_nm))

                    # Truncate data
                    truncated_y_data_list = self.data_y_list[device][0:upper_wavelength_to_consider_index]

                    # Get the max val from the truncated data.
                    max_val = max(truncated_y_data_list)

                # If not truncating the data
                else:

                    # Get the max val
                    max_val = max(self.data_y_list[device])

                # Calculate the spectrometer saturation level
                current_sat_level = max_val / self.spectrometer_sat_level
                self.logger.debug(f'Saturation: {round(current_sat_level * 100 , 3)} %')

                # If over the max signal
                if current_sat_level > self.spectrometer_target_max:

                    # Log
                    self.logger.debug(f'Too high: decreasing by {self.integration_times[f"device_{device}_{mode}_rate"]}.')

                    # Decrease the amount by the set step size
                    self.integration_times[f'device_{device}_{mode}'] -= 1 * self.integration_times[f'device_{device}_{mode}_rate']

                    # Start over
                    continue

                # If under the min signal
                if current_sat_level < self.spectrometer_target_min:

                    # Log
                    self.logger.debug(f'Too low: increasing by {self.integration_times[f"device_{device}_{mode}_rate"]}.')

                    # increase the amount by the set step size
                    self.integration_times[f'device_{device}_{mode}'] += 1 * self.integration_times[f'device_{device}_{mode}_rate']

                    # Start over
                    continue

                # A valid integration time has been found.
                self.logger.debug(f'Success! Final int for device {device}: {current_int_time}')

                # Store as a starting point for future calibrations.
                self.integration_times[f'device_{device}_{mode}'] = current_int_time  # Redundant

                # Log
                self.meta[f'Calibration device {device} {mode} int (ms)'] = current_int_time
                self.meta[f'Calibration device {device} {mode} timestamp'] = self.get_timestamp()
                self.calib_status[f'device_{device}_{mode}_calib'] = True

                # Break out of the While True loop
                break

        # Reset number of scans
        self.scans_to_average()

    def scans_to_average(self, scans=None):
        """
        Set the number of scans to integrate over on the instrument before returning
        any data.
        :param scans: int
        :return: None.
        """

        # If nothing passed, set to default
        if scans is None:
            requested_scans = self.scans_to_avg_default
        else:
            requested_scans = scans

        # If needs updating, perform update.
        if requested_scans != self.scans_to_avg_current:

            self.request.set_param(device=0, parameter='scans_to_avg', value=requested_scans)
            self.request.set_param(device=1, parameter='scans_to_avg', value=requested_scans)

            self.scans_to_avg_current = requested_scans
            self.meta['scans_to_avg actual'] = scans

    def lamps(self, **kwargs):
        """
        Set the lamps to a state.  See self.request.lamp for argument list.
        :param kwargs: Passed kwargs to self.request.lamp
        :return: None.
        """

        self.request.lamp(**kwargs)

    @_quiet
    def live_plot(self, mode=None):

        # Test arguments.
        if mode not in ['transmission', 'reflection']:
            raise ValueError("mode should be either 'transmission' or 'reflection'.")

        # Set up spectrometer
        self.set_mode(mode=mode)

        # Create the figure
        self._init_plot(char=mode[0])

        while True:
            # Get data from instruments
            if mode == 'transmission':
                self.get_transmission(set_lights=False)
            elif mode == 'reflection':
                self.get_reflection(set_lights=False)

            # Update the plot
            self._update_plot(char=mode[0], livemode=True)

            # Render the plot
            plt.pause(0.001)

    def _time_since_last_call(self):
        """
        Calculate the frame rate since this was last called.
        :return: fps since last call (float)
        """

        current_time = time.time()

        time_diff = current_time - self.time_log

        self.time_log = current_time

        return time_diff

    def save_measurement(self, mode=None, filepath=None, filename=None):
        """
        Save the stored reflection data to file.
        :param filename:
        :param filepath:
        :param mode:
        :return: None.
        """

        if mode == 'transmission':
            chars = ['t']
        elif mode == 'reflection':
            chars = ['r']
        elif mode == 'both':
            chars = ['t', 'r']
        else:
            raise ValueError("type should be 'transmission', 'reflection', or 'both'.")

        file_paths = []
        for char in chars:
            if char == 't':
                data = self.T_data
                mode = 'transmission'
            elif char == 'r':
                data = self.R_data
                mode = 'reflection'
            else:
                raise ValueError('type should be "transmission" or "reflection"')

            # Generate path
            data_path = Path(filepath)

            if '{}' in filename:
                file_name = filename.format(char) + '.csv'
                meta_filename = filename.format(char) + '.json'
            else:
                file_name = f'{filename}_{char}-data.csv'
                meta_filename = f'{filename}_{char}-meta.json'

            csv_p = data_path / file_name

            if self.test_mode or not self.enabled:
                shutil.copyfile(src=os.path.join('.', 'emulated_data', file_name),
                                dst=os.path.join(filepath, file_name))
            else:
                # Save dataframe
                data.to_csv(csv_p)

            file_paths.append(csv_p)
            # The plotting lines below have been commented out to improve stability, as they were throwing tk errors
            # TODO Fix this.

            # # Generate plot
            # self._init_plot(char=char)
            # self._update_plot(char=char)
            #
            # # Save plot
            # self.figure.savefig(str(data_path / f'{filename}_{char}-plot.pdf'), ext='pdf')
            # plt.close('all')

            if not self.test_mode:  # TODO: see how much can be allowed out of this conditional
                # Calculate relevant data
                self.meta[f'Baseline {mode} age (s)'] = \
                    self.time_diff_between_datetime_strings(
                        start=self.meta[f'Baseline {mode} timestamp'],
                        stop=self.meta['Spectra timestamp']
                        )

                for device in [0, 1]:
                    if self.calib_status[f'device_{device}_{mode}_calib']:
                        self.meta[f'Calibration device {device} {mode} age (s)'] = \
                            self.time_diff_between_datetime_strings(
                                start=self.meta[f'Calibration device {device} {mode} timestamp'],
                                stop=self.meta['Spectra timestamp']
                            )

            # Save metadata
            meta_p = data_path / meta_filename
            with open(meta_p, 'w') as file:
                json.dump(self.meta,
                          file,
                          sort_keys=True,
                          indent=4,
                          )

            file_paths.append(meta_p)

        return file_paths

    def _init_plot(self, char):
        """
        Generate a quick plot of passed x and y data.
        :return: matplotlib.pyplot.figure object.
        """

        if char == 't':
            data = self.T_data
        elif char == 'r':
            data = self.R_data
        else:
            data = self.R_data

        # Setup objects
        self.figure = plt.figure(figsize=(17, 9.5))
        self.axes_calib = self.figure.add_subplot(2, 1, 1)
        self.axes_raw = self.figure.add_subplot(2, 1, 2)

        # Plot raw light
        self.axes_raw.plot(
            data['x_(nm)'],
            data['baseline_light'] / 1000,
            c='red',
            # alpha=0.2,
            label='Light baseline',
        )

        # Plot raw dark
        self.axes_raw.plot(
            data['x_(nm)'],
            data['baseline_dark'] / 1000,
            c='black',
            # alpha=0.2,
            label='Dark baseline',
        )

        # Add crossover line
        self.axes_raw.axvline(
            x=self.crossover_point,
            c='grey'
        )

        # If plotting reflectance data,add the reference mirror reflectance to the plot
        if char == 'r':
            self.axes_calib.plot(
                self.R_data['x_(nm)'],
                self.R_data['baseline_mirror'],
                c='green',
                label='Reference mirror reflectance',
            )

        self.axes_calib.axvline(
            x=self.crossover_point,
            c='grey'
        )

        # Add 0 and sat line
        self.axes_raw.axhline(
            y=self.spectrometer_sat_level / 1000,
            c='grey',
            label='Saturation level'
        )

        self.axes_raw.axhline(
            y=0,
            c='grey'
        )

        # Add 0 and 1 line
        self.axes_calib.axhline(
            y=0,
            c='grey'
        )

        self.axes_calib.axhline(
            y=1,
            c='grey'
        )

        # Format
        self.axes_calib.set_xlabel('Wavelength (nm)')
        self.axes_calib.set_ylabel('Calibrated intensity')
        self.axes_calib.set_ylim(-0.2, 1.2)
        self.axes_calib.autoscale(enable=True, axis='x', tight=True)
        self.axes_calib.grid(linestyle=':')
        self.axes_calib.set_xticks(range(200, 1900, 100))

        self.axes_raw.set_xlabel('Wavelength (nm)')
        self.axes_raw.set_ylabel('Raw intensity (thousand counts)')
        self.axes_raw.set_ylim(-5, 70)
        self.axes_raw.autoscale(enable=True, axis='x', tight=True)
        self.axes_raw.grid(linestyle=':')
        self.axes_raw.set_xticks(range(200, 1900, 100))

        plt.subplots_adjust(
            left=0.05,
            right=0.975,
            bottom=0.05,
            top=0.95,
        )

        self.artist_on_plot = False

    def _update_plot(self, char, livemode=False):

        if char == 't':
            data = self.T_data
        elif char == 'r':
            data = self.R_data
        else:
            data = self.R_data

        # Delete old plots
        if self.artist_on_plot:
            self.plot_1.pop(0).remove()
            self.plot_2.pop(0).remove()
            self.plot_3.pop(0).remove()
            self.plot_5.remove()

            self.plot_text.remove()
            del self.plot_1
            del self.plot_2
            del self.plot_3
            del self.plot_5
            del self.plot_text

        # Plot calibrated signal
        self.plot_1 = self.axes_calib.plot(
            data['x_(nm)'],
            data['calibrated_signal'],
            c='blue',
            alpha=0.2
        )

        self.plot_2 = self.axes_calib.plot(
            data['x_(nm)'],
            data['calibrated_signal_smoothed'],
            c='blue'
        )

        # Plot raw signal
        self.plot_3 = self.axes_raw.plot(
            data['x_(nm)'],
            data['raw_signal'] / 1000,
            c='blue',
            # alpha=0.2,
            label='Signal',
        )

        # Blinker
        if self.blinker:
            alpha = 1
        else:
            alpha = 0

        # Add legend
        # legend = plt.legend(loc='center right')
        # legend_calib = self.axes_calib.legend(loc='center right')

        if livemode:
            self.blinker = not self.blinker

            rect1 = patches.Rectangle((1705, -0.15), 50, 0.1, facecolor='lightgrey', alpha=alpha)
            self.plot_5 = self.axes_calib.add_patch(rect1)

            self.artist_on_plot = True

            # Add time / FPS rate
            time_count = self._time_since_last_call()
            text = f'Sampling rate: {round(time_count, 4)} s / {round(1 / time_count, 4)} Hz'
            self.plot_text = self.axes_calib.text(0.99, 0.98, text,
                                                  horizontalalignment='right',
                                                  verticalalignment='top',
                                                  transform=self.axes_calib.transAxes)

    def set_mode(self, mode=None):

        # Turn on lamp
        self.set_lights(mode=mode)

        # Set sensitivities
        for device in [0, 1]:
            self.request.set_param(device=device, parameter='int_time', value=self.integration_times[f'device_{device}_{mode}'])

        # Set the rotary shutter
        if mode == 'reflection':
            self.rotary_shutter.block_beam()
        elif mode == 'transmission':
            self.rotary_shutter.unblock_beam()
        else:
            pass
        # Set scans to average
        self.scans_to_average()

        pass

    def perform_measurement(self, mode=None):

        time.sleep(2)
        if self.test_mode:
            return

        if mode == 'transmission':
            self.get_transmission()
        elif mode == 'reflection':
            self.get_reflection()
        elif mode == 'both':
            self.get_transmission()
            self.get_reflection()
        else:
            raise ValueError("mode should be either 'transmission', 'reflection', or 'both'.")

    def measure_and_save(self, mode='both', filepath=None, filename=None):
        # TODO: EMULATE using enabled flag, and mark 'both' first, then full emulation later.

        if mode not in ['transmission', 'reflection', 'both']:
            raise ValueError("mode must be 'transmission', 'reflection', or 'both'.")

        if not self.test_mode:
            self.meta['filepath'] = filepath
            self.meta['filename'] = filename

        self.logger.debug(f'Peforming {mode} measurement...')
        self.perform_measurement(mode=mode)

        self.logger.debug(f'Saving {mode} measurement...')
        return self.save_measurement(mode=mode, filepath=filepath, filename=filename)

    def get_timestamp(self):

        return datetime.datetime.now().strftime(self.datetime_format)

    def set_scans(self, scans=None):
        self.scans_to_avg_default = scans

    def time_diff_between_datetime_strings(self, start=None, stop=None):

        start_time = datetime.datetime.strptime(start, self.datetime_format)
        stop_time = datetime.datetime.strptime(stop, self.datetime_format)
        diff = stop_time - start_time
        return diff.total_seconds()


if __name__ == '__main__':

    # Path
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG)
    logging.basicConfig(level=logging.DEBUG,
                        handlers=[stream_handler]
                        )
    # Perform calibration speedup test
    # if True:
    #     spec = Stellarnet(rotary_shutter_axis=5)
    #     spec.set_scans(1)
    #
    #     # Time calibration with no prior calibration
    #     start_1 = time.time()
    #     spec.perform_calibration(mode='transmission')
    #     stop_1 = time.time()
    #
    #     # Time calibration with prior calibration
    #     start_2 = time.time()
    #     spec.perform_calibration(mode='transmission')
    #     stop_2 = time.time()
    #
    #     # Print results
    #     print(f'calibration 1 took {round(stop_1 - start_1)} s.')
    #     print(f'calibration 2 took {round(stop_2 - start_2)} s.')
    #     print(spec.integration_times)
    #     sys.exit(0)

    # Setup and test the spectrometers
    spec = Stellarnet()
    spec.set_scans(20)
    # input('Open shutter')
    # spec.perform_calibration(mode='transmission', saturation_wavelength=None)
    # spec.perform_baseline(mode='transmission')
    # input('Close shutter')
    # spec.perform_calibration(mode='reflection', saturation_wavelength=None)
    # spec.perform_baseline(mode='reflection')

    input('Place the gold slide in the beam path.')
    spec.perform_calibration(mode='reflection')
    spec.perform_reflection_baseline_bright()
    input('Remove the gold slide from the beam path.')
    spec.perform_reflection_baseline_dark()
    input('Place sample in beam path.')
    spec.live_plot(mode='reflection')

from ada_peripherals_private.stellarnet.stellarnet_request import stellarnet_request
from ada_peripherals_private.stellarnet.rotary_shutter import RotaryShutter
from ada_peripherals_private.stellarnet import stellarnet_driver3
from abc import ABC, abstractmethod
import copy
import csv
import datetime
import dill
import logging
from math import ceil
import os
import time
import matplotlib.pyplot as plt
import matplotlib.patches
import numpy as np
import pandas as pd
from scipy.interpolate.interpolate import interp1d
from usb import USBError

logger = logging.getLogger(__name__)


# Replaces stellarnet_server_functions::stellarnet_spectrometers
class SpectrometerCollection:
    # Replaces __init__();  indirect _connect()
    def __init__(self, crossover_wavelength=900, emulate=False, emulation_csv=None):
        """
        An interface to access two spectrometers with overlapping detection ranges, through a single array of measurements.
        :param crossover_wavelength: point of map stitching
        :param emulate: bool for circumventing dependence on physical instruments offline
        :param emulation_csv: a path to a csv file holding the Pandas DataFrame to use if emulation is on
        """
        self.logger = logger.getChild(self.__class__.__name__)
        self.crossover_wavelength = crossover_wavelength
        # Default value of None when used in slice gives full array
        self.vis_upper_pixel = None
        self.nir_lower_pixel = None

        self._vis_detector = None
        self._nir_detector = None

        self.emulate = emulate
        if emulate:
            if emulation_csv is None:
                # Additional behaviours non-trivial to guard against, and is usually undesirable anyway
                raise FileNotFoundError('No data was passed for the spectroscopy suite to emulate using!')
            # Load emulation data into a DataFrame
            with open(emulation_csv, 'r') as data:
                self.emulated_frame = pd.read_csv(data)
            self._wavelength_map = self.emulated_frame['x_(nm)'].values.astype(dtype=float)
        else:
            self.connect_devices()
            # Determine crossover points for both sides
            # Replaces stellarnet.py::_get_x_axes_from_spectrometers;indirect stellarnet_request.py::read_lambda();
            # stellarnet_server_functions.py::get_lambda(), _calculate_lambda()  (sic)
            # Determine crossover upper bound in UVVIS detector (device 0)
            vis_lambdas = [self._vis_detector.compute_lambda(i) for i in range(self._vis_detector.get_pixel_count())]
            for index, wavelength in enumerate(vis_lambdas):
                if wavelength > crossover_wavelength:
                    self.vis_upper_pixel = index

            # Determine crossover lower bound in NIR detector (device 1)
            nir_lambdas = [self._nir_detector.compute_lambda(i) for i in range(self._nir_detector.get_pixel_count())]
            for index, wavelength in enumerate(nir_lambdas):
                if wavelength < crossover_wavelength:
                    self.nir_lower_pixel = index + 1

            # Crop data and stitch together x axes
            # Replaces stellarnet.py::_determine_x_axis_from_crossover()
            self._wavelength_map = np.array(vis_lambdas[:self.vis_upper_pixel] + nir_lambdas[self.nir_lower_pixel:])

    @property
    def wavelength_map(self):
        """An array of the wavelength values corresponding to the detector pixels we are reading from."""
        return copy.copy(self._wavelength_map)

    def connect_devices(self, vis_dev_id='18082022', nir_dev_id='18083012',):
        """
        Connects to the vis and nir spectrometers with the respective provided device ids.
        :param vis_dev_id: id of UVVIS spectrometer
        :param nir_dev_id: id of NIR spectrometer
        :return:
        """

        # Decreasing the reference count to 0 should also work, but being extra defensive here with live resources.
        if self._vis_detector is not None:
            del self._vis_detector
        if self._nir_detector is not None:
            del self._nir_detector

        # Find a list of instruments connected, and initializes them with firmware code at stellarnet.hex
        instruments = stellarnet_driver3.find_devices()

        # Loop through instruments
        for instrument in instruments:

            # Get instrument ID.
            instrument_id = instrument.get_device_id()

            # Assign instruments based upon their ID.
            if instrument_id == vis_dev_id:  # UV-Vis spectrometer
                self._vis_detector = instrument
            elif instrument_id == nir_dev_id:  # IR spectrometer
                self._nir_detector = instrument
            else:
                raise Warning(f'A connected Stellarnet device does not have a recognized ID: {instrument_id}.'
                              'Please record this down and update the id  records if you intend to use this device.')

        if self._vis_detector is None:
            raise stellarnet_driver3.NotFoundError(
                'Stellarnet device 0 was not found on any connection! Is it turned on?')
        if self._nir_detector is None:
            raise stellarnet_driver3.NotFoundError(
                'Stellarnet device 1 was not found on any connection! Is it turned on?')

    # Replaces stellarnet.py::_get_spectra_from_spectrometers;
    # indirect stellarnet_request.py::read_spectra(); stellarnet_server_functions.py::read(), _read()
    def read_spectra(self, stitched=True):
        """
        Read merged spectroscopy data from all detectors.
        :param stitched: bool, chooses whether to return as a single array or separate arrays.
        :return: NumPy array(int) or tuple(array(int), array(int))
        """
        # vis_raw_data = np.array(self._vis_detector.read_spectrum())
        # nir_raw_data = np.array(self._nir_detector.read_spectrum())
        # return [vis_raw_data.tolist(), nir_raw_data.tolist()]

        # # Code above exactly flow of original. Code below equivalent.
        # return [self._vis_detector.read_spectrum(), self._nir_detector.read_spectrum()]

        if self.emulate:
            if stitched:
                # Retrieve the canned data
                return self.emulated_frame['raw_signal'].values.astype(dtype=int)
            else:
                # Return two arrays. Might not work as they sre of different sizes to expected, but
                return (self.emulated_frame['raw_signal'].values.astype(dtype=int),
                        self.emulated_frame['raw_signal'].values.astype(dtype=int))
        else:
            interface_claim_failures = 0  # Keeping track here for scope
            while True:  # Keep trying to read until success
                try:
                    vis_raw_data = self._vis_detector.read_spectrum()
                    nir_raw_data = self._nir_detector.read_spectrum()

                    if stitched:
                        # Merge spectra before returning
                        return np.array(vis_raw_data[:self.vis_upper_pixel] + nir_raw_data[self.nir_lower_pixel:])
                    else:
                        # Return separately, to be unpacked
                        return vis_raw_data, nir_raw_data
                except TimeoutError as te:
                    self.logger.error(str(te))
                    self.logger.info('Please disconnect and reconnect the Stellarnet USB cables'
                                     'and press enter to continue.')
                    input()
                    self.connect_devices()  # Reconnect
                except USBError as ue:
                    self.logger.error(str(ue))
                    interface_claim_failures += 1
                    if interface_claim_failures < 5:
                        self.logger.info('Maybe we\'ve got this... retrying!')
                        time.sleep(1)
                        self.connect_devices()  # Reconnect
                    else:
                        self.logger.info('Well that didn\'t work... You got a better idea?'
                                         'Jiggle the cables and press enter to continue!')
                        input()
                        self.connect_devices()

    # Replaces set_config()
    def set_config(self, device: str, **kwargs):
        # Apparently there is actually only int_time and scans_to_avg ever being set
        """
        Sets the device configuration.

        :param device: string; device to set params for.
        :param int_time: (optional) Integer; the integration time in milliseconds.
        :param x_timing: (optional) Integer; the XTiming rate.
        :param x_smooth: (optional) Integer; the boxcar smoothing window size.
        :param scans_to_avg: (optional) Integer; the # of scans to be averaged together.
        :param temp_comp: (optional) Integer; temperature compensation (not implemented).
        """
        if not self.emulate:
            if device == 'vis':
                self._vis_detector.set_config(**kwargs)
            elif device == 'nir':
                self._nir_detector.set_config(**kwargs)
            else:
                raise ValueError('Could not understand device to set params for')


class Lamp(ABC):
    @abstractmethod
    def on(self):
        pass

    @abstractmethod
    def off(self):
        pass

    @abstractmethod
    def shutter_close(self):
        pass

    @abstractmethod
    def shutter_open(self):
        pass


class ArduinoLamp(Lamp):
    def on(self):
        pass

    def off(self):
        pass

    def shutter_close(self):
        pass

    def shutter_open(self):
        pass


class HTTPLamp(Lamp):
    def __init__(self, mode: str, lamp_server: stellarnet_request = None):
        self._request = lamp_server  # Default value of None means lamps are user-controlled.
        self.mode = mode  # 'T' or 'R'
        self.lamps_state = 'off'
        self.shutter_state = 'closed'
        pass

    def on(self):
        """Turn the lights on."""
        # Do nothing if already off
        if self.lamps_state == 'off':
            if self._request is None:  # If manual mode
                input(f'Please turn the {self.mode} lamps on, then press enter to continue.')
            else:
                self._request.lamp(self.mode, 'vis', True)
                self._request.lamp(self.mode, 'uv', True)
            self.lamps_state = 'on'

    def off(self):
        """Turn the lights off."""
        # Do nothing if already on
        if self.lamps_state == 'on':
            if self._request is None:  # If manual mode
                input(f'Please turn the {self.mode} lamps off, then press enter to continue.')
            else:
                self._request.lamp(self.mode, 'vis', False)
                self._request.lamp(self.mode, 'uv', False)
            self.lamps_state = 'off'

    def shutter_close(self):
        """Stop the beams."""
        # Do nothing if already closed
        if self.shutter_state == 'open':
            if self._request is None:  # If manual mode
                input(f'Please close the {self.mode} shutter, then press enter to continue.')
            else:
                self._request.lamp(self.mode, 'shutter', False)
            self.shutter_state = 'closed'

    def shutter_open(self):
        """Let beams through."""
        # Do nothing if already open
        if self.shutter_state == 'closed':
            if self._request is None:  # If manual mode
                input(f'Please open the {self.mode} shutter, then press enter to continue.')
            else:
                self._request.lamp(self.mode, 'shutter', True)
            self.shutter_state = 'open'


class BaselineNotSetError(KeyError):
    pass


class SpectroscopyStation:
    def __init__(self, rotary_shutter_axis: int = -1, integration_constants: dict = {}, emulate=False, emulation_csv=None):
        """
        :param rotary_shutter_axis: axis number to control stand shutter. Leave at -1 to use manual mode.
        :param integration_constants: dict of integration time initial guesses and step sizes
        :param emulate: bool for circumventing dependence on physical instruments offline
        """
        self.logger = logger.getChild(self.__class__.__name__)
        self.meta = {}
        self.emulate = emulate
        if emulate:
            if emulation_csv is None:
                # Additional behaviours non-trivial to guard against, and is usually undesirable anyway
                raise FileNotFoundError('No data was passed for the spectroscopy suite to emulate using!')
            # Load emulation data into a DataFrame
            with open(emulation_csv, 'r') as data:
                self.emulated_frame = pd.read_csv(data)
            self._wavelength_map = self.emulated_frame['x_(nm)'].values.astype(dtype=int)
        self.rotary_shutter = RotaryShutter(rotary_shutter_axis)  # Shutter for switching between R and T modes
        self.spectro = SpectrometerCollection(emulate=emulate, emulation_csv=emulation_csv)
        if not emulate:
            # Connect to lamps through raspberry http
            lamp_server = stellarnet_request()
        else:
            lamp_server = None
        self.transmission_lamp = HTTPLamp(lamp_server=lamp_server, mode='T')
        self.reflection_lamp = HTTPLamp(lamp_server=lamp_server, mode='R')
        self.warm_up_lamps()

        default_integration_constants = {
            'vis_transmission_gain_rate': 5,
            'vis_transmission_time': 270,
            'nir_transmission_gain_rate': 5,
            'nir_transmission_time': 47,
            'vis_reflection_gain_rate': 1,
            'vis_reflection_time': 327,
            'nir_reflection_gain_rate': 1,
            'nir_reflection_time': 40,
        }
        # Override any constants that we are given
        self.integration_constants = {**default_integration_constants, **integration_constants}

    @staticmethod
    def _get_timestamp(datetime_format='%d-%m-%Y-%H-%M-%S-%f'):
        """Returns the current time formatted as declared."""
        return datetime.datetime.now().strftime(datetime_format)

    def _zzz(self, t):
        """A wrapper around standard sleep() to speed up offline runtime."""
        if not self.emulate:
            time.sleep(t)

    def warm_up_lamps(self):
        """Warms up the lamps to avoid inconsistent measurements."""
        self.transmission_lamp.on()
        self.reflection_lamp.on()
        self.transmission_lamp.shutter_close()
        self.reflection_lamp.shutter_close()
        # TODO: Think of a better schema to have an interruptable warm-up routine; possibly a threading.event
        self.logger.info('Warming up the spectroscopy lamps!')
        self._zzz(240)
        pass

    def power_down(self):
        """Power down to conserve lamp life."""
        self.logger.info('Powering down spectroscopy lamps...')
        self.transmission_lamp.off()
        self.reflection_lamp.off()
        pass

    def read_spectra(self, tag=''):
        """
        Read merged spectroscopy data from all detectors.
        :param tag: column name to read from should we be emulating
        :return: NumPy array(int)
        """
        if self.emulate:
            return self.emulated_frame[tag].values.astype(dtype=int)
        else:
            return self.spectro.read_spectra()

    def calibrate_integration_times(self, mode,
                                    convergence='logarithmic',
                                    target_saturation_upper_bound=0.95,  # relative to above amount
                                    target_saturation_lower_bound=0.85,  # ''
                                    # 2 ^ 16, highest resolvable value on spectrometer
                                    spectrometer_max_saturation=65536,
                                    guess_range=1000,
                                    ):
        """
        TODO: Make into binary search, and then insert into stress testing to see calibration reliability.
        Sets appropriate integration times such that we are able to hit 80-95% of our maximum saturation target.
        :param mode: either 'transmission' or 'reflection', the identity of the setup we are looking to calibrate
        :param convergence: 'linear' or 'logarithmic', dictates how new integration time guesses are generated.
        Linear maintains flat step counts and should be used when repeatable accurate guesses are possible,
        while logarithmic behaviour does significantly better in general with an unstable or unmaintained setup.
        Unknown keys default to linear behaviour, and logarithmic behaviour is implemented as a pseudo-binary search.
        :param target_saturation_upper_bound: 0 <= float <=1, maximum acceptable saturation range
        :param target_saturation_lower_bound: 0 <= float <=1, minimum acceptable saturation range
        :param spectrometer_max_saturation: int, value at which a reading from the spectrometer is considered saturated.
        On our devices, this is limited by a short int, which is in turn capped out at 2^16.
        :param guess_range: int, the user-defined size of the interval to search in, centered on an initial guess.
        Our setup will never exceed the default value unless anything goes physically wrong, but other setups may wish
        to have a larger limit. Currently only used in binary search mode, and is never a hard cap.
        :return:
        """
        if mode not in ['transmission', 'reflection']:
            raise ValueError("mode must be 'transmission' or 'reflection'")

        self.logger.info(f'Calibrating spectrometer sensitivity for {mode} measurements')
        if mode == 'transmission':
            self.rotary_shutter.unblock_beam()
            self.transmission_lamp.shutter_open()
        else:
            self.rotary_shutter.block_beam()
            self.reflection_lamp.shutter_open()

        if self.emulate:
            return  # Don't bother trying to fake calibrations

        # When calibrating for the vis detector, truncate the data to avoid the deuterium alpha line
        deuterium_cutoff_wavelength = 550  # nm  # TODO: Custom ignore ranges

        last_good_vis_index = None  # Default value accepts full array.
        # Avoid the deuterium alpha line
        vis_lambdas = [self.spectro._vis_detector.compute_lambda(i) for i in range(self.spectro._vis_detector.get_pixel_count())]  # TODO: remove into own SpectrometerCollection method.
        for index, wavelength in enumerate(vis_lambdas):
            if wavelength > deuterium_cutoff_wavelength:
                last_good_vis_index = index
                break

        # Set initial guesses
        vis_integration_time = self.integration_constants[f'vis_{mode}_time']
        nir_integration_time = self.integration_constants[f'nir_{mode}_time']

        # Set either initial leap or flat step, dependent on search behaviour
        if convergence == 'logarithmic':
            vis_integration_gain_rate = guess_range / 2
            nir_integration_gain_rate = guess_range / 2
        else:
            vis_integration_gain_rate = self.integration_constants[f'vis_{mode}_gain_rate']
            nir_integration_gain_rate = self.integration_constants[f'nir_{mode}_gain_rate']

        vis_calibrated = False
        nir_calibrated = False

        # Take only one reading at each point as we do not care about precision here. Reset at bottom to default of 10.
        self.spectro.set_config(device='vis', scans_to_avg=1)
        self.spectro.set_config(device='nir', scans_to_avg=1)
        while not (vis_calibrated and nir_calibrated):

            # Update with new times
            self.spectro.set_config(device='vis', int_time=vis_integration_time)
            self.spectro.set_config(device='nir', int_time=nir_integration_time)

            self.logger.info(f'Trying UVVIS integration time: {vis_integration_time},'
                             f'and NIR integration time: {nir_integration_time}')

            # Note: not sleeping here because read_spectrum() takes care of it.

            # Get current readings from spectrometers, in their entireties
            vis_levels, nir_levels = self.spectro.read_spectra(stitched=False)

            # Avoid the deuterium alpha line
            vis_levels = vis_levels[:last_good_vis_index]
            max_vis = max(vis_levels)
            max_nir = max(nir_levels)

            # Normalize against spectrometer resolution
            vis_sat = max_vis / spectrometer_max_saturation
            nir_sat = max_nir / spectrometer_max_saturation

            # Pseudo-binary search in logarithmic behaviour-- Note: assumes relatively stable setup
            if convergence == 'logarithmic':
                # Half search step, preferring a larger step on odd number divisions, and capping out at steps of size 1
                vis_integration_gain_rate = ceil(vis_integration_gain_rate/2)
                nir_integration_gain_rate = ceil(nir_integration_gain_rate/2)

            # Step for vis detector
            if vis_sat > target_saturation_upper_bound:
                self.logger.info(f'UVVIS saturation level exceeded target: {round(vis_sat * 100, 3)} %')
                vis_integration_time -= vis_integration_gain_rate
            elif vis_sat < target_saturation_lower_bound:
                self.logger.info(f'UVVIS saturation level short of target: {round(vis_sat * 100, 3)} %')
                vis_integration_time += vis_integration_gain_rate
            else:
                vis_calibrated = True
                self.meta[f'{mode} UVVIS integration time (ms)'] = nir_integration_time
                self.meta[f'{mode} UVVIS calibration timestamp'] = self._get_timestamp()
                self.logger.info(f'UVVIS integration successful with time: {vis_integration_time}')

            # Step for nir detector
            if nir_sat > target_saturation_upper_bound:
                self.logger.info(f'NIR saturation level exceeded target: {round(nir_sat * 100, 3)} %')
                nir_integration_time -= nir_integration_gain_rate
            elif nir_sat < target_saturation_lower_bound:
                self.logger.info(f'NIR saturation level short of target: {round(nir_sat * 100, 3)} %')
                nir_integration_time += nir_integration_gain_rate
            else:
                nir_calibrated = True
                self.meta[f'{mode} NIR integration time (ms)'] = nir_integration_time
                self.meta[f'{mode} NIR calibration timestamp'] = self._get_timestamp()
                self.logger.info(f'NIR integration successful with time: {nir_integration_time}')

        # Reset back to 10 scans now that we are done with high-speed mode.
        self.spectro.set_config(device='vis', scans_to_avg=10)
        self.spectro.set_config(device='nir', scans_to_avg=10)

    def _reflection_standard_interpolator(self, standard: str = '50_nm_aluminum_metal'):  # '10nm_chromium_120nm_gold'):
        """
        Convert the discrete known data points for the mirror into a continuous
        function that can be used to baseline the reflection data.
        :param standard: Name of mirror used.
        :return: None.
        """

        # Test
        if standard not in ['gold', '10nm_chromium_120nm_gold', '50_nm_aluminum_metal']:
            raise ValueError(f'{standard})_reflectance_standard.pickle does not exist.')

        # Read in the dataframe from the pickle
        standard_file = f'reflection_references/{standard}_reflectance_standard.pickle'
        self.meta['Reflection standard used'] = standard_file
        standard_mirror = dill.load(open(os.path.join(os.path.dirname(__file__), standard_file), 'rb'))

        # Fit a smoothing spline
        spline = interp1d(
            standard_mirror['wavelength (nm)'].values.astype(dtype=float),
            standard_mirror['reflection'].values.astype(dtype=float),
        )

        # Return function
        return spline

    # Replaces stellarnet.py::_perform_baseline_reflection();
    # indirect _perform_reflection_baseline_dark(), _perform_reflection_baseline_light(),
    def baseline_reflection(self):
        """
        Measures and stores the transmission baseline in the data attribute.
        This should be performed with a standard mirror.
        :return:
        """
        self.rotary_shutter.unblock_beam()
        self.transmission_lamp.shutter_close()
        self.reflection_lamp.shutter_close()

        # Record dark spectra
        self.logger.info('Recording reflection dark spectra...')
        self._zzz(1)
        baseline_dark = self.read_spectra('baseline_dark')

        # Record light spectra
        self.logger.info('Recording reflection bright spectra...')
        self.reflection_lamp.shutter_open()
        self._zzz(1)
        baseline_light = self.read_spectra('baseline_light')
        self.reflection_lamp.shutter_close()

        # Interpolate points from high-precision reflection calibration standard.
        reflection_reference_function = self._reflection_standard_interpolator()
        baseline_mirror = reflection_reference_function(self.spectro.wavelength_map.tolist())

        # Form the calibration  # Spectra / f(y1)-f(y0)
        self.reflection_baseline_calibration = baseline_mirror / (baseline_light - baseline_dark)

        # Save at end to be thread-safe. Costs a few lines but hardly any execution time or memory.
        self.reflection_baseline_dark = baseline_dark
        self.reflection_baseline_light = baseline_light
        self.reflection_baseline_mirror = baseline_mirror
        self.meta['Baseline reflection timestamp'] = self._get_timestamp()

    # Replaces stellarnet.py::_perform_baseline_transmission()
    def baseline_transmission(self):
        """
        Measures and stores the transmission baseline in the data attribute.
        This should be performed with no sample in the beam path.

        :return: None.
        """
        self.rotary_shutter.unblock_beam()
        self.transmission_lamp.shutter_close()
        self.reflection_lamp.shutter_close()

        # Record dark spectra
        self.logger.info('Recording transmission dark spectra...')
        self._zzz(1)
        self.transmission_baseline_dark = self.read_spectra('baseline_dark')
        # self.baseline_data_T_dark = self.data_y

        # Let the light through

        # Record light spectra
        self.logger.info('Recording transmission bright spectra...')
        self.transmission_lamp.shutter_open()
        self._zzz(1)
        self.transmission_baseline_light = self.read_spectra('baseline_light')
        self.transmission_lamp.shutter_close()

        self.meta['Baseline transmission timestamp'] = self._get_timestamp()
        self.logger.info('Transmission baseline complete.')

    def _read_reflection(self):
        """Measures reflection spectra data.
        Requires reflection baselines to exist.
        :returns: two arrays, normalized and raw data for which values are within (0, 1), and (1, 65536) respectively.
        """
        if self.meta.get('Baseline reflection timestamp') is None:
            raise BaselineNotSetError('Reflection baseline was not set before measurement!')
        self.logger.info('Measuring reflection spectra...')
        self.rotary_shutter.block_beam()
        self.reflection_lamp.shutter_open()
        self._zzz(1)
        raw_data = self.read_spectra('raw_signal')
        self.reflection_lamp.shutter_close()

        # Perform baseline correction:
        normalized_signal = (raw_data - self.reflection_baseline_dark) * self.reflection_baseline_calibration

        return normalized_signal, raw_data

    def _read_transmission(self):
        """Measures transmission spectra data.
        Requires transmission baselines to exist.
        :returns: two arrays, normalized and raw data for which values are within (0, 1), and (1, 65536) respectively.
        """
        if self.meta.get('Baseline transmission timestamp') is None:
            raise BaselineNotSetError('Transmisison baseline was not set before measurement!')
        self.logger.info('Measuring transmission spectra...')
        self.rotary_shutter.unblock_beam()
        self.transmission_lamp.shutter_open()
        self._zzz(1)
        raw_data = self.read_spectra('raw_signal')
        self.transmission_lamp.shutter_close()

        # Perform baseline correction
        normalized_signal = (raw_data - self.transmission_baseline_dark) / \
                            (self.transmission_baseline_light - self.transmission_baseline_dark)

        return normalized_signal, raw_data

    # Pass back data over saving
    def measure(self, mode):
        """
        :param mode: 'transmission', 'reflection', or 'both', indicating which measurements are desired.
        :return: The corresponding DataFrame(s) for the selected modes of operation.
                 If 'both' is selected as the mode of operation, the transmission DataFrame will come first.
        """
        if mode == 'transmission':
            normalized_signal, raw_data = self._read_transmission()  # Unfold values

            # Set up DataFrame columns
            data = {
                'x_(nm)': self.spectro.wavelength_map,
                'baseline_dark': self.transmission_baseline_dark,
                'baseline_light': self.transmission_baseline_light,
                'raw_signal': raw_data,
                'calibrated_signal': normalized_signal,
            }
            return pd.DataFrame(data)
        elif mode == 'reflection':
            normalized_signal, raw_data = self._read_reflection()  # Unfold values

            # Set up DataFrame columns
            data = {
                'x_(nm)': self.spectro.wavelength_map,
                'baseline_dark': self.reflection_baseline_dark,
                'baseline_light': self.reflection_baseline_light,
                'baseline_mirror': self.reflection_baseline_mirror,
                'baseline_calibration': self.reflection_baseline_calibration,
                'raw_signal': raw_data,
                'calibrated_signal': normalized_signal,
            }
            return pd.DataFrame(data)
        elif mode == 'both':
            t_normalized_signal, t_raw_data = self._read_transmission()  # Unfold values

            # Set up transmission DataFrame
            t_data = {
                'x_(nm)': self.spectro.wavelength_map,
                'baseline_light': self.transmission_baseline_light,
                'baseline_dark': self.transmission_baseline_dark,
                'raw_signal': t_raw_data,
                'calibrated_signal': t_normalized_signal,
            }

            r_normalized_signal, r_raw_data = self._read_reflection()  # Unfold values

            # Set up reflection DataFrame
            r_data = {
                'x_(nm)': self.spectro.wavelength_map,
                'baseline_dark': self.reflection_baseline_dark,
                'baseline_light': self.reflection_baseline_light,
                'baseline_mirror': self.reflection_baseline_mirror,
                'baseline_calibration': self.reflection_baseline_calibration,
                'raw_signal': r_raw_data,
                'calibrated_signal': r_normalized_signal,
            }

            return pd.DataFrame(t_data), pd.DataFrame(r_data)
        else:
            raise ValueError('Measurement mode not recognized.')

    def _init_plot(self, char='r', crossover_point=900):
        """
        Generate a quick plot of passed x and y data.
        :param char: mode to plot as
        :param crossover_point: point to insert axvline at
        :return: two matplotlib.pyplot.figure objects corresponding to raw and adjusted data, respectively;
                 initial plots of signals and fps data to be updated in live_mode()
        """

        if char == 't':
            normalized_signal, raw_data = self.measure('transmission')
            baseline_dark = self.transmission_baseline_dark
            baseline_light = self.transmission_baseline_light
        else:
            normalized_signal, raw_data = self.measure('reflection')
            baseline_dark = self.reflection_baseline_dark
            baseline_light = self.reflection_baseline_light

        # Setup objects
        self.figure = plt.figure(figsize=(17, 9.5))
        axes_calib = self.figure.add_subplot(2, 1, 1)
        axes_raw = self.figure.add_subplot(2, 1, 2)

        # Get the x-axis
        wavelength_map = self.spectro.wavelength_map

        # Plot raw dark baseline
        axes_raw.plot(
            wavelength_map,
            baseline_dark / 1000,
            c='black',
            # alpha=0.2,
            label='Dark baseline',
        )

        # Plot raw light baseline
        axes_raw.plot(
            wavelength_map,
            baseline_light / 1000,
            c='red',
            # alpha=0.2,
            label='Light baseline',
        )

        # Add crossover line
        axes_raw.axvline(
            x=crossover_point,
            c='grey'
        )

        # If plotting reflectance data,add the reference mirror reflectance to the plot
        if char == 'r':
            axes_calib.plot(
                wavelength_map,
                self.reflection_baseline_mirror,
                c='green',
                label='Reference mirror reflectance',
            )

        axes_calib.axvline(
            x=crossover_point,
            c='grey'
        )

        # Add 0 and sat line
        axes_raw.axhline(
            y=(2 ** 16) / 1000,
            c='grey',
            label='Saturation level'
        )

        axes_raw.axhline(
            y=0,
            c='grey'
        )

        # Add 0 and 1 line
        axes_calib.axhline(
            y=0,
            c='grey'
        )

        axes_calib.axhline(
            y=1,
            c='grey'
        )

        # Format
        axes_calib.set_xlabel('Wavelength (nm)')
        axes_calib.set_ylabel('Calibrated intensity')
        axes_calib.set_ylim(-0.2, 1.2)
        axes_calib.autoscale(enable=True, axis='x', tight=True)
        axes_calib.grid(linestyle=':')
        axes_calib.set_xticks(range(200, 1900, 100))

        axes_raw.set_xlabel('Wavelength (nm)')
        axes_raw.set_ylabel('Raw intensity (thousand counts)')
        axes_raw.set_ylim(-5, 70)
        axes_raw.autoscale(enable=True, axis='x', tight=True)
        axes_raw.grid(linestyle=':')
        axes_raw.set_xticks(range(200, 1900, 100))

        plt.subplots_adjust(
            left=0.05,
            right=0.975,
            bottom=0.05,
            top=0.95,
        )

        plot_raw = axes_raw.plot(
            wavelength_map,
            raw_data / 1000,
            c='blue',
            label='Signal',
        )

        plot_calib = axes_calib.plot(
            wavelength_map,
            normalized_signal,
            c='blue',
            alpha=0.2
        )

        rect1 = matplotlib.patches.Rectangle((1705, -0.15), 50, 0.1, facecolor='lightgrey', alpha=1)
        plot_rect = axes_calib.add_patch(rect1)  # Blinker rectangle

        plot_fps = axes_calib.text(0.99, 0.98, f'Sampling rate: 0 s / 0 Hz',
                                   horizontalalignment='right',
                                   verticalalignment='top',
                                   transform=axes_calib.transAxes)

        self.artist_on_plot = False

        return axes_raw, axes_calib, plot_raw, plot_calib, plot_rect, plot_fps

    def live_plot(self, mode):
        """
        Maintain a live view of the spectra being recorded.
        Assumes setup to be unchanged during operation.
        :param mode: 'transmission' or 'reflection, to define the recorded setup.
        :return:
        """
        if mode == 'transmission':
            self.transmission_lamp.shutter_open()
        elif mode == 'reflection':
            self.reflection_lamp.shutter_open()
        else:
            raise ValueError("mode should be either 'transmission' or 'reflection'.")

        # Get the x-axis
        wavelength_map = self.spectro.wavelength_map

        # Create the figure
        axes_raw, axes_calib, plot_raw, plot_calib, plot_rect, plot_fps = self._init_plot(char=mode[0])

        # Initialize blinker rectangles
        blinker = True
        rect0 = matplotlib.patches.Rectangle((1705, -0.15), 50, 0.1, facecolor='lightgrey', alpha=0)
        rect1 = matplotlib.patches.Rectangle((1705, -0.15), 50, 0.1, facecolor='lightgrey', alpha=1)

        # Start the clock
        last_time = time.time()

        while True:
            # Get data from instruments
            if mode is 'transmission':
                raw_data = self.read_spectra()  # Inherently and deliberately fails offline

                # Perform baseline correction
                normalized_signal = (raw_data - self.transmission_baseline_dark) / \
                                    (self.transmission_baseline_light - self.transmission_baseline_dark)

            else:  # mode is 'reflection'
                raw_data = self.read_spectra()  # Inherently and deliberately fails offline

                # Perform baseline correction
                normalized_signal = (raw_data - self.reflection_baseline_dark) * self.reflection_baseline_calibration

            # Update plots

            # plot_raw.pop(0).remove()
            # plot_calib.pop(0).remove()
            plot_raw.pop().remove()
            plot_calib.pop().remove()
            plot_rect.remove()
            plot_fps.remove()

            # Force garbage collection
            del plot_raw
            del plot_calib
            del plot_rect
            del plot_fps

            # Plot raw signal
            plot_raw = axes_raw.plot(
                wavelength_map,
                raw_data / 1000,
                c='blue',
                label='Raw signal',
            )

            # Plot calibrated signal
            plot_calib = axes_calib.plot(
                wavelength_map,
                normalized_signal,
                c='blue',
                alpha=0.2,
                label='Normalized signal',
            )

            # Blinker
            if blinker:
                plot_rect = axes_calib.add_patch(rect1)
            else:
                plot_rect = axes_calib.add_patch(rect0)

            # Add legend  # TODO: Unclear if unused or only side effects are used
            legend = plt.legend(loc='center right')
            legend_calib = axes_calib.legend(loc='center right')

            # Invert blink for next loop
            blinker = not blinker

            # Check the time
            this_time = time.time()
            time_count = this_time - last_time
            last_time = this_time

            # Add sampling period and rate
            text = f'Sampling rate: {round(time_count, 4)} s / {round(1 / time_count, 4)} Hz'
            plot_fps = axes_calib.text(0.99, 0.98, text,
                                       horizontalalignment='right',
                                       verticalalignment='top',
                                       transform=axes_calib.transAxes)

            # Render the plot
            plt.pause(0.001)

    # Usage may be obsoleted
    def set_scans(self):
        pass

    # ???
    def time_diff_between_datetime_strings(self, start=None, stop=None):
        pass


if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    # spooky_spooks = SpectrometerCollection()

    # del spooky_spooks
    kooky_kooks = SpectroscopyStation(emulate=True, emulation_csv=r"C:\Python Packages\zippleback\emulated_data\_uvvis_t-data.csv")
    kooky_kooks.calibrate_integration_times('transmission')
    kooky_kooks.baseline_transmission()
    print(kooky_kooks._read_transmission())

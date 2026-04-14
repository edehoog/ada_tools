"""
This file is made to test physical connections, rather than software correctness,
but do feel free to expand that later.
"""

import ada_tools.stellarnet.stellarnet_driver3 as stellarnet_driver3
import time


def stress_test(instrument: stellarnet_driver3.StellarNet, init_int_time=200, int_gain_rate=5, limit=200):
    # Dynamic integration time adjustment requires lamps and shutter to be set.
    iteration = 0
    instrument.set_config(int_time=init_int_time)
    int_time = init_int_time
    while iteration < limit:
        instrument.set_config(int_time=int_time)
        levels = instrument.read_spectrum()
        max_lvl = max(levels)
        sat = max_lvl/65536
        if sat < 0.85:
            int_time += int_gain_rate
        elif sat > 0.95:
            int_time -= int_gain_rate
        iteration += 1
        print(f'Reading #{iteration}: {sat} at {int_time}')


def scaling_stress_test(instrument: stellarnet_driver3.StellarNet, init_int_time=200, int_gain_rate=5, limit=200):
    # Dynamic integration time adjustment requires lamps and shutter to be set.
    iteration = 0
    instrument.set_config(int_time=init_int_time)
    int_time = init_int_time
    while iteration < limit:
        instrument.set_config(int_time=int_time)
        time.sleep((limit-iteration)/10)  # 20 s -> 0s
        levels = instrument.read_spectrum()
        max_lvl = max(levels)
        sat = max_lvl/65536
        if sat < 0.85:
            int_time += int_gain_rate
        elif sat > 0.95:
            int_time -= int_gain_rate
        iteration += 1
        print(f'Reading #{iteration}: {sat} at {int_time}')


def init_and_test_all():
    # Find a list of instruments connected, and initializes them with firmware code at stellarnet.hex
    instruments = stellarnet_driver3.find_devices()
    vis_dev_id = '18082022'
    nir_dev_id = '18083012'

    # Loop through instruments
    for instrument in instruments:

        # Get instrument ID.
        instrument_id = instrument.get_device_id()

        # Assign instruments based upon their ID.
        if instrument_id == vis_dev_id:  # UV-Vis spectrometer
            print('UV-Vis spectrometer found. Torturing until failure.')
            instrument.name = 'UV-Vis'
        elif instrument_id == nir_dev_id:  # IR spectrometer
            print('NIR spectrometer found. Torturing until failure.')
            instrument.name = 'NIR'

        try:
            stress_test(instrument)
            print(f'{instrument.name} spectrometer passed.')
        except TimeoutError:
            print(f'{instrument.name} spectrometer failed!')


if __name__ == '__main__':
    stellarnet_driver3.find_devices()

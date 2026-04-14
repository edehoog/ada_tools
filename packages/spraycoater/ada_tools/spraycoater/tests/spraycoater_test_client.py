import logging
from spraycoater.central_controller import CentralController
# from gantry_station.master_station_controller import GantryStationController
from ada_tools.tcpip_template import Comms
import time
from spraycoater.spraycoater_controller.point import Point
import numpy as np


logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

"""
If you REALLY want to use the computer namestring instead of the IP address,
you can add a DNS entry on the client side computer to resolve the namestring properly.
Otherwise, just use the public IP address.
"""
# SERVER_ADDRESS = ('CHEM-CCW-CB-104', 1027)  # address and port of SHENRON
# SERVER_ADDRESS = ('DESKTOP-PD880I0', 1027)  # address and port of Bismuth PC.
SERVER_ADDRESS = ('137.82.65.61', 1027)  # address and port of Bismuth PC.

class SpraycoaterComms(Comms):
    def __init__(self, server_address=None, header_length=35, timeout=3600):
        print("Start SpraycoaterComms.")
        self.logger = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            server_address = SERVER_ADDRESS
        Comms.__init__(self, station_class=CentralController, server_address=server_address, header_length=header_length, timeout=timeout)

if __name__ == '__main__':
    spraycoater = SpraycoaterComms(server_address=SERVER_ADDRESS)

    # manual 0 {'x': 15, 'y': -237.84, 'z': -75, 'z2': -60.09, 'units': 'mm'}
    # vial platform {'x': 438.25, 'y': -256.40, 'z': -72.45, 'units': 'mm'}

    # possible_heights = np.linspace(10, 25, 10+1)
    for _ in range(1):
        non_exp_params = {'sample_draw_location': {'x': 438.25, 'y': -252.5, 'z': -84.2, 'units': 'mm'},
                          'sample_draw_wait': 2,
                          'slide_location_index': 1,
                          'starting_point_offset': {'x': 0, 'y': 0, 'z': 0, 'units': 'mm'},
                          'spray_generator_power': 50,
                          'rinse_volume': 0.3,
                          'num_rinses': 1,
                          'solvent_load_volume': 0,
                          'rinse_generator_power': 50,
                          'rinse_flow_rate': 0.2,
                          'air_gap': 0.05,
                          'pierce_method': 'motor',
                          'min_temperature': 25,
                          'use_hot_plate': False,
                          'use_air_blade': True,
                          'path_type': 'raster',
                          'stream_video': True,
                          'record_video': True,
                          'move_up_during_pause': True}

        params = {'sample_draw_volume': 0.3,
                  'spray_volume': 0.3,
                  'spray_flow_rate': 0.005,
                  # 'spray_height': 12.96621322631836,
                  'spray_height': 15,
                  'spray_length': {'x': 0, 'y': -50, 'units': 'mm'},
                  'spray_width': {'x': 24, 'y': 0, 'units': 'mm'},
                  # 'num_lines': 12,
                  'num_lines': 5,
                  'num_passes': 3,
                  'combustion_time': 10,
                  'combustion_temp': 40}

        # 10, 25

        spraycoater.initialize_parameters(**non_exp_params)
        # print(spraycoater.perform_spraycoat(sample={"task_name": "spraycoat", "spray_path": spray_path, "spray_height": spray_height}))
        # print(spraycoater.perform_spraycoat(parameters=None))
        logger.info(spraycoater.perform_spraycoat(parameters=params))
        # print(spraycoater.perform_spraycoat())

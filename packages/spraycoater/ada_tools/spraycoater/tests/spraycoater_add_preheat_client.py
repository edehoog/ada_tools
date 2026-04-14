import logging
from spraycoater.central_controller import CentralController
# from gantry_station.master_station_controller import GantryStationController
from ada_tools.tcpip_template import Comms
import time
from spraycoater.spraycoater_controller.point import Point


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
    spraycoater.add_to_preheat_queue(50)

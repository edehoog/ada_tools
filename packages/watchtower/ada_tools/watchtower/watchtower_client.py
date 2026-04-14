import logging
logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

from watchtower import WatchtowerController
from ada_tools.tcpip_template import Comms

import time

"""
If you REALLY want to use the computer namestring instead of the IP address,
you can add a DNS entry on the client side computer to resolve the namestring properly.
Otherwise, just use the public IP address.
"""

# SERVER_ADDRESS = ('137.82.65.115', 1026)  # address and port of WATCHTOWER
SERVER_ADDRESS = ('137.82.65.60', 1026)  # address and port of WATCHTOWER


class WatchtowerComms(Comms):
    def __init__(self, server_address=None, header_length=35, timeout=3600):
        print("Start WatchtowerComms.")
        self.logger = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            server_address = SERVER_ADDRESS
        # print(server_address)
        Comms.__init__(self, station_class=WatchtowerController, server_address=server_address, header_length=header_length, timeout=timeout)

if __name__ == '__main__':
    watchtower = WatchtowerComms(server_address=SERVER_ADDRESS)
    print("Successful connection")
    watchtower.start_recording(recording_folder=r'C:\\Users\\Watchtower\\Videos\\')
    time.sleep(5)
    watchtower.stop_recording()

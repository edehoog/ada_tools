import logging
from ada_tools.tcpip_template import Comms
from ada_tools.ivium_potentiostat.ivium_control_object import IviumControlObject
import time

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

"""
If you REALLY want to use the computer namestring instead of the IP address,
you can add a DNS entry on the client side computer to resolve the namestring properly.
Otherwise, just use the public IP address.
"""
# SERVER_ADDRESS = ('137.82.65.205', 1026)  # address and port of test cell PC
SERVER_ADDRESS = ('127.0.0.1', 1026)  # address and port of test cell PC

class IviumComms(Comms):
    def __init__(self, server_address=None, header_length=35, timeout=3600):
        print("Start IviumComms.")
        self.logger = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            server_address = SERVER_ADDRESS
        Comms.__init__(self, station_class=IviumControlObject, server_address=server_address, header_length=header_length, timeout=timeout)

if __name__ == '__main__':
    ic = IviumComms(server_address=SERVER_ADDRESS)
    logger.info(ic.read_iv())
    ic.set_connection_mode(2)
    time.sleep(1)
    # gantry.home()

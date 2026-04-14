import logging
from ada_tools.tcpip_template import Comms

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

"""
If you REALLY want to use the computer namestring instead of the IP address,
you can add a DNS entry on the client side computer to resolve the namestring properly.
Otherwise, just use the public IP address.
"""
# SERVER_ADDRESS = ('CHEM-CCW-CB-10400-1', 1026)  # address and port of gantry server
# SERVER_ADDRESS = ('127.0.0.1', 1026)  # address and port of gantry server
# SERVER_ADDRESS = ('137.82.65.197', 1026)  # address and port of gantry server
# SERVER_ADDRESS = ('localhost', 1026)  # address and port of gantry server
# SERVER_ADDRESS = ('DESKTOP-NS3ICP6', 1026)  # address and port of SHENRON
SERVER_ADDRESS = ('137.82.65.71', 1026)  # address and port of SHENRON
# SERVER_ADDRESS = ('192.168.4.97', 1026)  # address and port of GantryServer


class GantryComms(Comms):
    def __init__(self, server_address=None, header_length=35, timeout=3600):
        self.__dict__["logger"] = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            server_address = SERVER_ADDRESS
        # print(server_address)
        Comms.__init__(self, server_address=server_address, header_length=header_length, timeout=timeout)


if __name__ == '__main__':
    gantry = GantryComms(server_address=SERVER_ADDRESS)
    gantry.home()
    gantry.standby()
    # gantry.go_to_probe()
    # print(gantry.go_to_probe())
    # # time.sleep(5)
    # gantry.bar()
    # gantry.stop()

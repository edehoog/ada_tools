import os
import logging
from ada_tools.tcpip_template import Comms

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

SERVER_ADDRESS = (os.environ['CHRONOS'], 1030)


class OptComms(Comms):
    def __init__(self, server_address=SERVER_ADDRESS, header_length=35, timeout=3600):
        self.__dict__["logger"] = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            server_address = SERVER_ADDRESS
        # print(server_address)
        Comms.__init__(self, server_address=server_address, header_length=header_length, timeout=timeout)


if __name__ == '__main__':
    opt = OptComms()
    print()

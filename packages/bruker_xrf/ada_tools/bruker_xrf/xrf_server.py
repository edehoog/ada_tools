import logging
import os
from ada_tools.bruker_xrf import XRF
import pickle
from ada_tools.tcpip_template import Server


logging.basicConfig(level="INFO")

logger = logging.getLogger(__name__)

SERVER_ADDRESS = (os.environ['COMPUTERNAME'], 1026)  # address and port of xrf server


# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


class XRFServer(Server):
    def __init__(self, server_address=None):
        # create logger
        self.__dict__["logger"] = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        logger.info(f"Start XRFServer")
        xrf = XRF()
        super().__init__(station=xrf, server_address=server_address)


if __name__ == '__main__':
    xrf_server = XRFServer(server_address=SERVER_ADDRESS)

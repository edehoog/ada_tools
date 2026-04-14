import logging
import os
from ada_tools.ivium_potentiostat.ivium_control_object import IviumControlObject
from ada_tools.tcpip_template import Server, MultiServer
import pickle

logging.basicConfig(level="INFO")

logger = logging.getLogger(__name__)

# SERVER_ADDRESS = ('137.82.65.205', 1026)  # address and port of test cell PC
# SERVER_ADDRESS = ('127.0.0.1', 1026)  # address and port of test cell PC
SERVER_ADDRESS = ('137.82.65.116', 1026)  # address and port of test cell PC

# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


class PotentiostatServer(MultiServer):
    def __init__(self, server_address=None):
        logger.info("Start PotentiostatServer.")
        Server.__init__(self, station=IviumControlObject(), server_address=server_address)


if __name__ == '__main__':
    ps_server = PotentiostatServer(server_address=SERVER_ADDRESS)

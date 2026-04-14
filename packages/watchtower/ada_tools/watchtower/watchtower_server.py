import logging

from watchtower import WatchtowerController
from ada_tools.tcpip_template import MultiServer
import pickle

logging.basicConfig(level="INFO")

logger = logging.getLogger(__name__)

# SERVER_ADDRESS = ('137.82.65.115', 1026)  # address and port of WatchtowerServer
SERVER_ADDRESS = ('137.82.65.60', 1026)  # address and port of WatchtowerServer

# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


class WatchtowerServer(MultiServer):
    def __init__(self, server_address=None):
        print("Start WatchtowerServer.")
        MultiServer.__init__(self, station=WatchtowerController(), server_address=server_address)


if __name__ == '__main__':
    wt_server = WatchtowerServer(server_address=SERVER_ADDRESS)

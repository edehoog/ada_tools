import logging
import os
# from gantry_station import GantryStation
from gantry_station.master_station_controller import GantryStationController
from ada_tools.tcpip_template import Server
import pickle

logging.basicConfig(level="INFO")

logger = logging.getLogger(__name__)

# COMPUTER_NAME = socket.gethostname() # os.environ["COMPUTERNAME"] throws a key error for NC.
# SERVER_ADDRESS = (os.environ['COMPUTERNAME'], 1026)  # address and port of GantryServer
# SERVER_ADDRESS = ('127.0.0.1', 1026)  # address and port of GantryServer
SERVER_ADDRESS = ('137.82.65.71', 1026)  # address and port of GantryServer
# SERVER_ADDRESS = ('192.168.4.97', 1026)  # address and port of GantryServer


# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


class GantryServer(Server):
    def __init__(self, server_address=None):
        print("Start GantryServer.")
        super().__init__(station=GantryStationController(), server_address=server_address)


if __name__ == '__main__':
    gs_server = GantryServer(server_address=SERVER_ADDRESS)

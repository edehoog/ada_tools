import logging
import os
from spraycoater.central_controller import CentralController
from ada_tools.tcpip_template import Server, MultiServer
import pickle
import time

logger = logging.getLogger(__name__)

# logger.info(os.path.join("logs", time.strftime("%Y%m%d_%H%M%S")+".log"))

# COMPUTER_NAME = socket.gethostname() # os.environ["COMPUTERNAME"] throws a key error for NC.
# SERVER_ADDRESS = (os.environ['COMPUTERNAME'], 1027)  # address and port of GantryServer
SERVER_ADDRESS = ('137.82.65.61', 1027)  # address and port of GantryServe
# SERVER_ADDRESS = ('127.0.0.1', 1026)  # address and port of GantryServer
# SERVER_ADDRESS = ('137.82.65.206', 1026)  # address and port of GantryServer


# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


# class SpraycoaterServer(Server):
class SpraycoaterServer(MultiServer):
    def __init__(self, server_address=None):
        print("Start SpraycoaterServer.")
        control_object = CentralController()
        control_object.init_all()
        super().__init__(station=control_object, server_address=server_address)


if __name__ == '__main__':
    # logging.basicConfig(level="INFO", filename=os.path.join("logs", time.strftime("%Y%m%d_%H%M%S")+".log"))
    sc_server = SpraycoaterServer(server_address=SERVER_ADDRESS)

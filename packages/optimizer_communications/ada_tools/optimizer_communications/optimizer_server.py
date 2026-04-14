import logging
import os
from ada_tools.optimizer_communications.optimizer import Optimizer
from ada_tools.tcpip_template import Server
import pickle


logging.basicConfig(level="INFO")

logger = logging.getLogger(__name__)

SERVER_ADDRESS = (os.environ['COMPUTERNAME'], 1030)  # address and port of xrf server


# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


class OptServer(Server):
    def __init__(self, server_address=None):
        # create logger
        self.__dict__["logger"] = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        logger.info(f"Start Optimizer")
        # connect to optimizer
        self.optimizer = Optimizer()
        super().__init__(station=self.optimizer, server_address=server_address)


if __name__ == '__main__':
    opt_server = OptServer()

import logging
import os
from ada_tools.sample_id.sample_id_reader import SampleReader
import pickle
from ada_tools.tcpip_template import Server


logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

SERVER_ADDRESS = (os.environ['COMPUTERNAME'], 3072)


# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


class SampleReaderServer(Server):
    def __init__(self, server_address=None):
        # create logger
        self.__dict__["logger"] = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        logger.info(f"Start SampleReaderServer")
        sample_reader = SampleReader(1)
        super().__init__(station=sample_reader, server_address=server_address)


if __name__ == '__main__':
    sample_reader_server = SampleReaderServer(server_address=SERVER_ADDRESS)

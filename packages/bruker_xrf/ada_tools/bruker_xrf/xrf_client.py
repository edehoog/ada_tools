import time
import logging
from ada_tools.tcpip_template import Comms

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

SERVER_ADDRESS = ('B-JTKFJ23', 1026)  # address and port of xrf server


class XRFComms(Comms):
    def __init__(self, server_address=None, header_length=30, timeout=3600):
        # create logger
        self.__dict__["logger"] = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        self.logger.info("Start XRFComms.")
        if server_address is None:
            server_address = SERVER_ADDRESS
        super().__init__(server_address=server_address,
                         header_length=header_length,
                         timeout=timeout)
        self.logger.info("XRFComms object created.")


if __name__ == '__main__':
    xrf = XRFComms(server_address=SERVER_ADDRESS)
    for i in range(20):
        logger.info("Opening door...")
        xrf.open_door()
        time.sleep(5)
        assert xrf.door_open()
        logger.info(f"Door detected as open.")
        logger.info("Closing door...")
        xrf.close_door()
        time.sleep(5)
        assert not xrf.door_open()
        logger.info(f"Door detected as closed.")
        print(xrf.door_open())

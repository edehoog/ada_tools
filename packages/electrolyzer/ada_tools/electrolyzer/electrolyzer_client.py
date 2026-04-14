import time
import logging
import os
from ada_tools.tcpip_template import Comms

from functools import wraps

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

SERVER_ADDRESS = (os.environ['CHEM-CCW-CB-10400-1'], 1031)  # address and port of test cell server


class TestCellDummy:
    def __init__(self):
        pass

    def remote_load_config(self, config_name):
        pass

    def remote_run_experiment(self, save_path):
        pass

    def remote_process_data(self, save_path, calibration_folder):
        pass


class TestCellComms(Comms):
    def __init__(self, server_address=None, header_length=35, timeout=3600):
        # create logger
        self.logger = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        self.logger.info("Start TestCellComms.")
        if server_address is None:
            server_address = SERVER_ADDRESS
        super().__init__(station_class=TestCellDummy,
                         server_address=server_address,
                         header_length=header_length,
                         timeout=timeout)
        self.logger.info("TestCellComms object created.")


if __name__ == '__main__':
    testcell = TestCellComms(server_address=SERVER_ADDRESS)
    logger.info("remote loading experiment")
    testcell.remote_load_config(config_name="KED_main_electrolysis.json")
    logger.info("remote loading done")
    time.sleep(3)
    logger.info("remote begin experiment")
    testcell.remote_run_experiment(save_path=r"\\ALFRED\ada-nas\test\test_cell", calibration_folder=r"20220128_154744_hum")
    logger.info("remote experiment done")

    # print(xrf.door_open())

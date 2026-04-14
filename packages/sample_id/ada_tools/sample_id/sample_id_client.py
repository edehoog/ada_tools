import logging
import os
from ada_tools.tcpip_template import Comms
import pickle
import sys
import time


logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

SERVER_ADDRESS = (os.environ['COMPUTERNAME'], 3072)


class SampleReaderComms(Comms):
    def __init__(self, server_address=None, header_length=30, timeout=3600):
        # create logger
        self.__dict__["logger"] = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        self.logger.info("Start SampleReaderComms.")
        if server_address is None:
            server_address = SERVER_ADDRESS
        super().__init__(server_address=server_address,
                         header_length=header_length,
                         timeout=timeout)
        self.logger.info("SampleReaderComms object created.")

    def send_message_await_reply(self, message, silent=True):
        if not self.mute:
            self.logger.info(f'connection to server at {self.address}')
        if self.sock is None:
            raise Exception('Socket not created')

        message = bytes(message, 'utf-8')
        self.sock.sendall(message)

        data = b""
        header = self.sock.recv(self.header_length)
        self.logger.info(header)
        data_length = int(pickle.loads(header))

        start_time = time.time()
        while len(data) < data_length:
            packet = self.sock.recv(min(self.packet_length, data_length - len(data)))
            if not packet:
                # Handle data not received completely, e.g., request retransmission
                raise Exception('Data not received completely')

            data += packet

            if not silent or data_length > 100000:
                done = int(50 * len(data) / data_length)
                elapsed_time = time.time() - start_time

                if data_length < 1024:
                    display_length = data_length
                    display_data = len(data)
                    display_units = 'bytes'
                else:
                    display_length = data_length / 1024
                    display_data = len(data) / 1024
                    display_units = 'kilobytes'

                if not self.mute:
                    if elapsed_time != 0:
                        sys.stdout.write("\rdownload progress [%s%s] %.0f out of %.0f %s (%.0f kb/s)" % (
                        '=' * done, ' ' * (50 - done), display_data, display_length, display_units,
                        (len(packet) / 1024) / elapsed_time))
                    else:
                        sys.stdout.write("\rdownload progress [%s%s] %.0f out of %.0f %s (? kb/s)" % (
                        '=' * done, ' ' * (50 - done), display_data, display_length, display_units))
                    sys.stdout.flush()
                start_time = time.time()

        try:
            result = pickle.loads(data)
            return result
        except Exception as e:
            # Handle unpickling errors
            raise Exception('Error during unpickling') from e


if __name__ == '__main__':
    sample_reader = SampleReaderComms(server_address=SERVER_ADDRESS)
    result = sample_reader.read(100, 1)
    logger.info(f"Sample: {result}")

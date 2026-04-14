import logging
from ada_tools.obs_video.obs_video import ObsVideo
from ada_tools.tcpip_template import Comms
import time
from spraycoater.spraycoater_controller.point import Point


logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

"""
If you REALLY want to use the computer namestring instead of the IP address,
you can add a DNS entry on the client side computer to resolve the namestring properly.
Otherwise, just use the public IP address.
"""
SERVER_ADDRESS = ('137.82.65.208', 1030)  # address and port of Bismuth PC.

class VideoComms(Comms):
    def __init__(self, server_address=None, header_length=35, timeout=3600):
        print("Start VideoComms.")
        self.logger = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            server_address = SERVER_ADDRESS
        Comms.__init__(self, station_class=ObsVideo, server_address=server_address, header_length=header_length, timeout=timeout)

if __name__ == '__main__':
    video = VideoComms(server_address=SERVER_ADDRESS)
    # video.stop_streaming()
    # video.start_streaming()

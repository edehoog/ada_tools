import logging
import os
from ada_tools.obs_video.obs_video import ObsVideo
# from spraycoater.central_controller import CentralController
from ada_tools.tcpip_template import Server, MultiServer
import pickle

logging.basicConfig(level="INFO")

logger = logging.getLogger(__name__)

SERVER_ADDRESS = ('137.82.65.208', 1030)  # address and port of Bismuth

# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)

class VideoServer(MultiServer):
    def __init__(self, server_address=None):
        print("Start VideoServer.")
        control_object = ObsVideo(connect=True, streaming=True, recording=True)
        control_object.is_running = True
        Server.__init__(self, station=control_object, server_address=server_address)

if __name__ == '__main__':
    video_server = VideoServer(server_address=SERVER_ADDRESS)

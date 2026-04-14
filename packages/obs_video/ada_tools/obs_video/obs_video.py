import logging
import time
from obswebsocket import obsws, requests, events
from obswebsocket.exceptions import ConnectionFailure
import threading
import os
from unittest.mock import MagicMock
logger = logging.getLogger(__name__)


class ObsVideoError(Exception):
    pass


class ObsVideoResponseError(ObsVideoError):
    def __init__(self, message, response):
        super().__init__(message)
        self.response = response
        self.response_error = response.datain['error']


class ObsConnectionError(ObsVideoError):
    pass


class ObsVideo:
    def __init__(self, host='localhost', port=4444, password=None, connect=True, streaming=True, recording=True):
        """
        :param host:
        :param port:
        :param password:
        :param connect:
        :param streaming: If True, will begin streaming immediately.
        """
        self.logger = logger.getChild(self.__class__.__name__)
        self.initialize_success = False
        self.socket = None
        if not streaming and not recording:
            self.logger.info("OBS: Streaming and recording flags both false. OBS will be emulated.")
            return
        self.logger.info("OBS: connecting to OBS web socket...")
        self.socket = obsws(host, port, password)
        self.recording_folder = None
        self.connected = False
        self.is_recording = False
        self.last_record_start = None
        if connect:
            self.connect()

        # Always be streaming
        if streaming:
            self.start_streaming()
        else:
            self.stop_streaming()
        self.stop_recording()

        self.initialize_success = True

    def __del__(self):
        if self.socket is not None:
            self.stop_streaming()
            self.stop_recording()

    def connect(self, retries=3):
        for _ in range(retries):
            # Keep trying!
            try:
                self.socket.connect()
                self.connected = True
                break
            except ConnectionFailure as err:
                self.logger.info('Failed to connect to OBS. Please check that it is open and press enter to continue.')
                input()
                time.sleep(1)  # Wait a bit before retrying
        else:  # We tried {retries} times and we still were unable to connect. There's gotta be something else at hand.
            # Last try
            try:
                self.socket.connect()
                self.connected = True
            except ConnectionFailure as err:
                raise ObsConnectionError(f'Error connecting to OBS: {err}')

    def disconnect(self):
        self.socket.disconnect()
        self.connected = False

    def request(self, request):
        try:
            response = self.socket.call(request)
        except ConnectionFailure:
            raise ObsConnectionError(f'Error connecting to OBS')

        if not response.status:
            raise ObsVideoResponseError(f'Error sending OBS request: {response}', response)

    def set_recording_folder(self, recording_folder):
        self.recording_folder = recording_folder
        self.request(requests.SetRecordingFolder(recording_folder))

    def start_recording(self, recording_folder=None, max_recording_time=7200, retries=1, retry_delay=1):
        if recording_folder:
            if not os.path.exists(recording_folder):
                os.makedirs(recording_folder, exist_ok=True)
            self.set_recording_folder(recording_folder)
        try:
            self.request(requests.StartRecording())
            if max_recording_time != 0:
                self.timer = threading.Thread(target=self.recording_timer, args=(max_recording_time,))
                self.timer.start()
            logger.info(f"Starting recording, auto-shutoff set to {max_recording_time} seconds.")
        except ObsVideoResponseError as err:
            # if the recording is already active, try stopping it before starting the recording again
            if err.response_error == 'recording already active' and retries > 0:
                self.stop_recording()
                time.sleep(retry_delay)
                self.start_recording(recording_folder=recording_folder,
                                     max_recording_time=max_recording_time,
                                     retries=retries-1,
                                     retry_delay=retry_delay)
                time.sleep(retry_delay)
            else:
                raise err

    def stop_recording(self):
        try:
            self.request(requests.StopRecording())
            self.is_recording = False
            self.last_record_start = None
            logger.info(f"Recording stopped.")
        except ObsVideoResponseError as err:
            # catch response errors, and ignore the error if the recording is already stopped
            if err.response_error == 'recording not active':
                logger.debug("OBS: recording not active, ignoring.")
            else:
                raise err

    def recording_timer(self, timer_in_seconds):
        self.last_record_start = time.time()
        self.is_recording = True
        while self.is_recording:
            if time.time() - self.last_record_start > timer_in_seconds:
                self.stop_recording()
            else:
                # logger.debug(f"{time.time() - self.last_record_start}, {timer_in_seconds}")
                time.sleep(1)

    def start_streaming(self):
        try:
            self.request(requests.StartStreaming())
            logger.info(f"Starting stream.")
        except ObsVideoResponseError as err:
            if err.response_error == 'streaming already active':
                logger.debug("OBS: streaming already active, ignoring.")
            else:
                raise err

    def stop_streaming(self):
        try:
            self.request(requests.StopStreaming())
            logger.info(f"Stopping stream.")
        except ObsVideoResponseError as err:
            if err.response_error == 'streaming not active':
                logger.debug("OBS: streaming not active, ignoring.")
            else:
                raise err


    # def start_interval_recording(self,
    #                              recording_folder=None,
    #                              interval=10,
    #                              retries=1,
    #                              retry_delay=1):
    #     if not os.path.exists(recording_folder):
    #         os.makedirs(recording_folder)
    #     self.record_worker = threading.Thread(target=self.interval_worker,
    #                                           args=(recording_folder, interval, retries, retry_delay))
    #     self.is_recording = True
    #     self.record_worker.start()
    #
    # def stop_interval_recording(self):
    #     self.is_recording = False
    #     self.record_worker.join()
    #
    # def interval_worker(self,
    #                     recording_folder=None,
    #                     interval=10,
    #                     retries=1,
    #                     retry_delay=1):
    #     last_start_time = None
    #     while self.is_recording:
    #         if last_start_time is None:
    #             self.start_recording(recording_folder=recording_folder, retries=retries, retry_delay=retry_delay)
    #             last_start_time = time.time()
    #         elif time.time() - last_start_time > interval:
    #             self.stop_recording()
    #             last_start_time = None
    #             time.sleep(1)
    #         else:
    #             time.sleep(1)
    #     self.stop_recording()


if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    obs_video = ObsVideo()
    obs_video.start_streaming()
    time.sleep(5)
    obs_video.stop_streaming()
    # base_folder = r'D:\spraycoater_video'
    # campaign_number = '7394023'
    # sample_number = '112'
    # recording_folder = os.path.join(base_folder, campaign_number,sample_number)
    # # max_recording_time = 7200
    # max_recording_time = 10
    # obs_video.start_recording(recording_folder=recording_folder, max_recording_time=max_recording_time)
    # time.sleep(100)
    # obs_video.start_interval_recording(recording_folder=os.path.join(base_folder, campaign_number,sample_number), interval=5)
    # time.sleep(20)
    # obs_video.stop_interval_recording()

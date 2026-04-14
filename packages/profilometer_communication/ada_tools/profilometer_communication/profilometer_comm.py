import socket
import struct
import time
import logging

logger = logging.getLogger(__name__)


HOME_SCANNER_STAGE = 5037
GET_STAGE_XY_POS = 5002
SET_STAGE_XY_POS = 5003
MOVE_TO_SAFE_Z_HEIGHT = 5008
UNLOAD_STAGE = 5001
OPEN_VISION_RECIPE = 2000
OPEN_AUTOMATION_RECIPE = 2003
MOVE_TO_Z_MEASURE = 5009
RUN_AUTOMATION = 9009
QUERY_STATUS_EX = 100
SYSTEM_STAUS_EX = 200
AUTOMATION_PROGRESS_STATUS = 201
QUERY_STATUS = 1
STATUS_READY = 2

SERVER_ADDRESS = ('HMV', 1025)  # address and port of profilometry server


def decorator(method):
    def decorated_method(*args, **kwargs):
        # Before stuff
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # default protocals
        sock.connect(SERVER_ADDRESS)
        result = method(socket=sock, *args, **kwargs)
        # After stuff
        sock.close()
        return result
    return decorated_method


class ProfilometerComms:
    def __init__(self, address=('HMV', 1025)):
        self.address = address
        global SERVER_ADDRESS

        SERVER_ADDRESS = self.address

        # create logger
        self.logger = logger.getChild(self.__class__.__name__)
        self.unload_sample()

    @decorator
    def send_message_await_reply(self, ID, length, data=None, intdata=None, byte_data=None, socket=None):
        header = self.encode_header(ID, length)
        if length > 0:
            if intdata is None:
                if byte_data is None:
                    header = header + bytes(data, 'utf-8')
                else:
                    header = header + byte_data
            else:
                header = header + struct.pack('<I', intdata)
        socket.sendall(header)
        result = self.decode_header(socket.recv(8))
        result['data'] = ''
        if result['length'] > 0:
            ret_data = socket.recv(result['length'])
            result['data'] = ret_data
        return result

    def load_sample(self):
        reply = self.send_message_await_reply(ID=HOME_SCANNER_STAGE, length=0)  # home scanner stage - must be done after an unload
        self.logger.info('home stage - ' + str(reply))
        reply = self.send_message_await_reply(ID=GET_STAGE_XY_POS, length=0)
        self.logger.info('stage position - ' + str(reply))
        status = self.get_server_status()
        self.logger.debug(status)

    def unload_sample(self):
        reply = self.send_message_await_reply(ID=MOVE_TO_SAFE_Z_HEIGHT, length=0)
        self.logger.info('safe height stylus - ' + str(reply))
        reply = self.send_message_await_reply(ID=UNLOAD_STAGE, length=0)
        self.logger.info('unload stage - ' + str(reply))

    def run_automation(self):
        # open vision recipe
        data = 'C:\\ProgramData\\Bruker\\Vision\\Data\\ZB\\recipes\\pd_zb_slow.visrcp'
        reply = self.send_message_await_reply(ID=OPEN_VISION_RECIPE, length=len(data), data=data)
        self.logger.info('open vision recipe - ' + str(reply))

        # open automation recipe
        data = 'C:\\ProgramData\\Bruker\\Vision\\Data\\ZB\\recipes\\pd_zb_slow.autorcp'
        reply = self.send_message_await_reply(ID=OPEN_AUTOMATION_RECIPE, length=len(data), data=data)
        self.logger.info('open automation recipe - ' + str(reply))

        # lower stylus - this step is now required
        data = bytearray(struct.pack('b', 1)) + bytearray(struct.pack('f', 0.0)) + bytearray(struct.pack('f', -3.0))
        reply = self.send_message_await_reply(ID=SET_STAGE_XY_POS, length=9, byte_data=data)
        self.logger.info('moving stylus to 0, -75 mm - ' + str(reply))
        reply = self.send_message_await_reply(ID=MOVE_TO_Z_MEASURE, length=0)
        self.logger.info('lower stylus - ' + str(reply))

        # run automation
        reply = self.send_message_await_reply(ID=RUN_AUTOMATION, length=0)
        self.logger.info('run automation - ' + str(reply))
        idle = False
        time.sleep(5)
        while not idle:  # check to see if idle = automation is done
            reply = self.send_message_await_reply(ID=QUERY_STATUS_EX, length=0)  # idle check
            self.logger.debug(reply)
            if reply['ID'] == SYSTEM_STAUS_EX:
                if struct.unpack('<I', reply['data'])[0] == 0:
                    idle = True
            time.sleep(5)
        status = self.get_server_status()
        self.logger.debug(status)

        # safe height stylus and home stage
        reply = self.send_message_await_reply(ID=MOVE_TO_SAFE_Z_HEIGHT, length=0)
        self.logger.info('safe height stylus - ' + str(reply))
        reply = self.send_message_await_reply(ID=HOME_SCANNER_STAGE, length=0)
        self.logger.info('home stage - ' + str(reply))

    def get_server_status(self):  # check and return server status
        status = self.send_message_await_reply(ID=1, length=0)  # get server status
        return status

    def encode_header(self, ID, length):  # converts int ID and length to byte string header
        coded_ID = struct.pack('<I', ID)
        coded_length = struct.pack('<I', length)
        return coded_ID+coded_length

    def decode_header(self, header):  # decodes the 8 byte header into message ID and message length
        ID = (struct.unpack('<I', header[:4]))
        length = (struct.unpack('<I', header[4:]))
        return{'ID': ID[0], 'length': length[0]}

    def get_progress(self, message):  # does not currently work
        if message['ID'] != AUTOMATION_PROGRESS_STATUS:
            self.logger.debugo(message)
            return 'cannot get progress'
        current = (struct.unpack('<I', message['data'][:4]))
        total = (struct.unpack('<I', message['data'][4:]))
        return str((current / total) * 100) + '%'

    def profile_sample(self):  # this function for testing only, recreated in zippleback for acutal control
        status = self.get_server_status()
        self.logger.debug(status)
        if status['ID'] != STATUS_READY:  # status ready
            self.load_sample()
            status = self.get_server_status()
        if status['ID'] == STATUS_READY:
            self.logger.debug(status)
            self.unload_sample()
            print('Place sample on stage - press enter to continue')
            input()
            self.load_sample()
            self.run_automation()
            self.unload_sample()
            print('Please remove sample - press enter to continue')
            input()
            self.load_sample()


if __name__ == '__main__':
    profile_communicator = ProfilometerComms()
    profile_communicator.profile_sample()

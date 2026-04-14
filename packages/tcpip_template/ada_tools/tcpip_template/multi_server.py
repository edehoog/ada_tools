import json
import logging
from ada_tools.tcpip_template.tcpip import TCPIPServer
import pickle
import threading
from unittest.mock import Mock

logging.basicConfig(level="INFO")

logger = logging.getLogger(__name__)

# COMPUTER_NAME = socket.gethostname() # os.environ["COMPUTERNAME"] throws a key error for NC.
# SERVER_ADDRESS = (os.environ['COMPUTERNAME'], 1026)  # address and port of GantryServer
# SERVER_ADDRESS = ('127.0.0.1', 1026)  # address and port of GantryServer
# SERVER_ADDRESS = (COMPUTER_NAME, 1026)  # address and port of GantryServer
SERVER_ADDRESS = ('localhost', 1026)  # address and port of GantryServer


# encoding/decoding functions
def serialise(obj):
    return pickle.dumps(obj)


def deserialise(b):
    return pickle.loads(b)


class MultiServer(TCPIPServer):
    def __init__(self, station=None, server_address=None):
        # create logger
        self.logger = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            self.server_address = SERVER_ADDRESS
        else:
            self.server_address = server_address
        TCPIPServer.__init__(self, self.server_address)

        if station is None:
            self.station = Mock()
        else:
            self.station = station
            if not hasattr(self.station, 'is_running'):
                self.station.is_running = True
        self.running = True
        self.main_loop()

    def shutdown(self):
        self.running = False

    def __del__(self):
        self.shutdown()

    def on_new_client(self, connection, client_address):
        # get the command
        raw_command = self.get_message(connection, client_address)
        command = json.loads(raw_command.decode("utf-8"))
        self.logger.info(f'server recieved {command}')
        function = command['function']
        args = command['args']
        kwargs = command['kwargs']

        # prepare return data
        ret = {
            'function': function,
            'args': args,
            'kwargs': kwargs,
        }

        # do the command, with basic error handling
        try:
            if function == "dir":
                result = dir(self.station)
                result = {attribute: callable(getattr(self.station, attribute)) for attribute in result}
            else:
                result = getattr(self.station, function)(*args, **kwargs)
            ret['result'] = result

            ret['status'] = 0
        except Exception as e:
            ret['result'] = str(e)
            ret['status'] = 1
        print(ret["result"])

        # prepare the reply
        reply = pickle.dumps(ret)
        self.return_reply(connection, reply)

    def main_loop(self):
        # Wait for a connection
        while self.station.is_running and self.is_running:
            # get the connection
            connection, client_address = self.sock.accept()
            _t = threading.Thread(target=self.on_new_client, args=(connection, client_address), daemon=True)
            _t.start()

            # with self.get_message_return_reply():
            #     command = json.loads(self.buffer.decode("utf-8"))
            #     self.logger.info(f'server recieved {command}')
            #
            #     function = command['function']
            #     args = command['args']
            #     kwargs = command['kwargs']
            #
            #     # return data
            #     ret = {
            #         'function': function,
            #         'args': args,
            #         'kwargs': kwargs,
            #     }
            #
            #     # basic error handling
            #     try:
            #         result = getattr(self.station, function)(*args, **kwargs)
            #         ret['result'] = result
            #
            #         ret['status'] = 0
            #     except Exception as e:
            #         ret['result'] = str(e)
            #         ret['status'] = 1
            #     print(ret["result"])
            #
            #     self.reply = pickle.dumps(ret)

    @property
    def is_running(self):
        return self.running


if __name__ == '__main__':
    server = MultiServer()

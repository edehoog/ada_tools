import socket
import json
import logging
from ada_tools.tcpip_template.tcpip import TCPIPClient

from functools import wraps

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

"""
If you REALLY want to use the computer namestring instead of the IP address,
you can add a DNS entry on the client side computer to resolve the namestring properly.
Otherwise, just use the public IP address.
"""
SERVER_ADDRESS = ('localhost', 1026)  # address and port of server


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


class Comms(TCPIPClient):
    def __init__(self, server_address=None, header_length=35, timeout=20):
        # have to set attributes using __dict__ because __setattr__ is overridden
        # create logger
        self.__dict__['logger'] = logger.getChild(self.__class__.__name__)
        # self.logger = logger.getChild(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if server_address is None:
            server_address = SERVER_ADDRESS
        # self.station_class = station_class
        self.__dict__["client_dict"] = {"dir": True}  # needed for the dir command to work as a one off
        TCPIPClient.__init__(self, address=server_address, header_length=header_length, timeout=timeout)
        result = self.run_command("dir", args=[], kwargs={})["result"]
        self.__dict__["client_dict"] = result

    def __del__(self):
        if self.sock:
            self.sock.close()

    def run_command(self, function, args, kwargs):
        command = json.dumps({
            'function': function,
            'args': args,
            'kwargs': kwargs
        })
        # basic error check
        assert function in self.client_dict, "Station class does not have that method available"

        with self.open_connection():
            response = self.send_message_await_reply(message=command, silent=False)

        if response['status'] != 0:
            raise ValueError(response['result'])
        return response

    # def __dir__(self):
    #     return self.client_dict

    def __getattr__(self, item):
        if item in self.client_dict:
            def func(*args, **kwargs):
                pass

            is_method = self.client_dict[item]
            if not is_method:  # item is an attribute so we want to get the attribute
                response = self.run_command("__getattribute__", args=[item], kwargs={})
                return response["result"]

            @wraps(func)
            def _wrapped(*args, **kwargs):
                # convert args to kwargs
                response = self.run_command(item, args, kwargs)
                return response["result"]

            return _wrapped
        else:
            # Wrap a function that will raise the exception.
            def func():
                raise AttributeError

            return func
            # raise AttributeError

    def __setattr__(self, item, value):
        if item in self.client_dict:
            response = self.run_command("__setattr__", args=[item, value], kwargs={})
            return
        elif hasattr(self, item):
            self.__dict__[item] = value
        else:
            raise AttributeError


if __name__ == '__main__':
    comms = Comms(server_address=("142.103.143.150", 1026), timeout=600)
    print(comms.client_dict)
    # # time.sleep(5)
    comms.home()
    comms.standby()

    # comms.stop() # Note that this implementation of stop in example_station unsets server.running, and shuts off the server.

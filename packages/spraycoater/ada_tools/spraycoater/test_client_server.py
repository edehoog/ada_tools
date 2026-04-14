import unittest
import time
import logging
import statistics
from .spraycoater_client import SpraycoaterComms
from .spraycoater_server import SpraycoaterServer
import os
import socket
import sys

class TestSpraycoater(unittest.TestCase):

    @classmethod
    def setUpClass(self):
        server_address = ('127.0.0.1', 1026)
        self.server = SpraycoaterServer(server_address=server_address)

    @classmethod
    def tearDownClass(self):
        server_address = ('127.0.0.1', 1026)
        client = SpraycoaterComms(server_address=server_address)
        client.stop() # make sure to shut off server in case next test needs to make a server.

    def setUp(self) -> None:
        logging.basicConfig(level=logging.DEBUG)

    def test_server_open(self):
        server_address = ('127.0.0.1', 1026)
        # server = SpraycoaterServer(server_address=server_address)
        client = SpraycoaterComms(server_address=server_address)
        # client.stop() # make sure to shut off server in case next test needs to make a server.

    def test_client_no_such_function(self):
        server_address = ('127.0.0.1', 1026)  # address and port of gantry server
        # server = SpraycoaterServer(server_address=server_address)
        client = SpraycoaterComms(server_address=server_address)
        self.assertRaises(AttributeError, client.asdf)
        # client.stop() # make sure to shut off server in case next test needs to make a server.

    def test_client_connection_refused(self):
        address = ('127.0.0.2', 1026)  # address and port of gantry server
        client = SpraycoaterComms(server_address=address)
        self.assertRaises(ConnectionRefusedError, client.foo)

    def test_client_server_connect(self):
        server_address = ('127.0.0.1', 1026)  # address and port of gantry server
        # server = SpraycoaterServer(server_address=server_address)
        client = SpraycoaterComms(server_address=server_address)
        client.foo()
        client.bar()
        # client.stop() # make sure to shut off server case next test needs to make a server.

    def test_client_connection_gaierror(self):
        # server_address = ('nonsense', 1026)  # address and port of gantry server
        client = SpraycoaterComms()
        self.assertRaises(socket.gaierror, client.foo)

if __name__ == "__main__":
    # unittest.main(verbosity=0, exit=False)
    unittest.main(exit=False)
    sys.exit(0)
    # unittest.main()

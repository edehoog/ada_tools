import unittest
import time
import logging
import statistics
from client import Comms
from server import Server
import os

class TestGantry(unittest.TestCase):

    def setUp(self) -> None:
        logging.basicConfig(level=logging.DEBUG)

    def test_connect(self):
        comms = Comms()

    def test_client_server_connect(self):
        server = Server()
        client = Comms()
        client.foo()
        client.bar()
        client.stop()


if __name__ == "__main__":
    unittest.main()

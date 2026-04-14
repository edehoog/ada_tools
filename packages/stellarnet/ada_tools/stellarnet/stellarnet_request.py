# Calls the stellarnet controller server remotely.
# Fraser Parlane
# Nov 16, 2018

from urllib import parse, request
import json
import requests
import socket
import warnings
import platform
import time
import logging

logger = logging.getLogger(__name__)


# TODO: Fraser, fix exceptions being too general and catching all exceptions.
# Sends commands to the Stellarnet control box via POST requests
class stellarnet_request(object):

    def __init__(self,
                 ip='hyperion.local',
                 port='5000'):

        self.logger = logger.getChild(self.__class__.__name__)
        self.port = port
        self.get_ip_from_hostname(ip=ip)
        self.spec_state = {
            0: {},
            1: {},
        }


        self.url = f'http://{self.ip}:{self.port}/'

    def get_ip_from_hostname(self, ip='hyperion.local'):

        # If on a Windows machine
        if platform.system() == 'Windows':
            try:
                address = socket.getaddrinfo(ip, None, socket.AF_INET6)
                self.ip = '[' + address[0][4][0].split('%')[0] + ']'
                self.ping_server()

            except Exception as e:
                warnings.warn('Hyperion could not be raised on the IPv6 address.  This code will run slow - get Fraser.')
                self.logger.error(e)
                self.ip = ip

        # If a mac, just use local address.
        else:
            self.ip = ip

    # Ping the server with a GET request
    def ping_server(self):

        self.ping_response = requests.get(f'http://{self.ip}:{self.port}')
        self.ping_text = self.ping_response.text
        if self.ping_text == "I was gonna tell a time travelling joke but you guys didn't like it.":
            pass
        else:
            raise ValueError('Ping response from server was not the secret message.')


    # Send the request to the controller
    def _perform_request(self, data=None):

        # Check dict
        if not isinstance(data, dict):
            raise ValueError('Data must be a dict.')

        # If the data being passed is related to scans_to_avg or integration times, store this for error recovery
        if data['command'] == 'param':

            # Log into this class to allow for device reset on error recovery
            self.spec_state[data['state']['device']][data['state']['parameter']] = data['state']['value']

        # Prepare data for post request
        parsed_data = parse.urlencode(data).encode()

        # Prepare POST request
        request_data = request.Request(self.url, data=parsed_data)

        # Continually attempt to get the response
        while True:

            try:

                # Perform POST request
                response = request.urlopen(request_data, timeout=60)
                break

            except Exception as e:

                try:

                    self.logger.error('The Hyperion server has encountered a fatal error, and a reboot has been initiated.')
                    self.logger.error('Please see the error log on Hyperion for more information.')

                    wait_time_sec = 80
                    for i in range(wait_time_sec):
                        time.sleep(1)
                        self.logger.error('\r' + f'The request will be reattempted in {wait_time_sec-i} seconds.')

                    # print('')

                    # Fetch the new IP address of the server.
                    self.get_ip_from_hostname()

                    # Recover the state of the spectrometers
                    for spec_key, spec_value in self.spec_state.items():
                        for param_key, param_val in spec_value.items():

                            # Build the request data
                            recovery_data = {
                                'command': 'param',
                                'state': {
                                    'device': spec_key,
                                    'parameter': param_key,
                                    'value': param_val,
                                }
                            }

                            # Prepare data for post request
                            recovery_parsed_data = parse.urlencode(recovery_data).encode()

                            # Prepare POST request
                            recovery_request_data = request.Request(self.url, data=recovery_parsed_data)

                            # Perform URL request
                            recovery_response = request.urlopen(recovery_request_data)

                    self.logger.error('Spectrometer state was successfully recovered!')

                    # Perform POST request
                    response = request.urlopen(request_data)
                    self.logger.error('Initial request successfully resubmitted!')
                    break

                except Exception as e:
                    self.logger.error(e)
                    self.logger.error('The spectrometer failed to recover due to the exception above. This script will now wait 30 seconds, and attempt to recover again.')
                    time.sleep(30)

        # Get data
        response_data = response.read()

        # Return POST data
        return response_data


    def test(self):

        data = {'command': 'test'}
        response = self._perform_request(data=data)
        if response == b'True':
            return
        else:
            self.logger.error('Unable to perform server test.')
            raise ValueError('Unable to perform server test.')

    # Get the lambda values from the Stellarnets
    def read_lambda(self):

        # Prepare the command for lambda
        data = {'command': 'lambda'}

        # Perform request.
        response = self._perform_request(data=data)

        # Process the JSON
        json_str = response.decode("utf-8")
        json_dict = json.loads(json_str)
        json_data = json_dict['data']

        # Return the data
        return json_data

    # Read spectroscopy data from Stellarnets
    def read_spectra(self):

        # Prepare command for server.
        data = {'command': 'read'}

        # Perform request.
        response = self._perform_request(data=data)

        # Process the JSON
        json_str = response.decode("utf-8")
        json_dict = json.loads(json_str)
        json_data = json_dict['data']

        # Return the data
        return json_data

    def lamp(self, lamp=None, func=None, state=None):

        if lamp not in ['T', 'R']:
            self.logger.error('Lamp must be "T" or "R"')
            raise ValueError('Lamp must be "T" or "R"')
        if func not in ['vis', 'uv', 'shutter']:
            self.logger.error('Lamp must be "vis", "uv", or "shutter"')
            raise ValueError('Lamp must be "vis", "uv", or "shutter"')
        if state not in [True, False]:
            self.logger.error('State must be True or False')
            raise ValueError('State must be True or False')

        state = {
            'lamp':lamp,
            'func':func,
            'state':state
        }


        data = {'command': 'lamp',
                'state': state}

        response = self._perform_request(data=data)

    def set_param(self, device=None, parameter=None, value=None):

        if device not in [0, 1]:
            self.logger.error('Device must be 0 or 1.')
            raise ValueError('Device must be 0 or 1.')
        if parameter not in ['int_time', 'scans_to_avg']:
            self.logger.error('Param must be "int_time" or "scans_to_avg".')
            raise ValueError('Param must be "int_time" or "scans_to_avg".')

        state = {
            'device': device,
            'parameter': parameter,
            'value': value,
        }

        data = {'command': 'param',
                'state': state
                }

        response = self._perform_request(data=data)

if __name__ == "__main__":

    control = stellarnet_request()
    control.test()

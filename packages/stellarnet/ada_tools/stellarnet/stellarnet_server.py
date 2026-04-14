#! /usr/bin/python
# A small Flask server for the Raspberry Pi to listen for commands.

# import numpy as np
# import pandas as pd
import time
from ast import literal_eval
from flask import Flask, request
from flask.json import jsonify
from stellarnet_server_functions import stellarnet_lightsources, stellarnet_spectrometers
import datetime
import sys
import os

app = Flask(__name__)

def startup_tests():

    # Initiate and test the lightsources
    lightsources.test(fast=True)

    # Initiate the spectrometers
    spectrometers.test()

    # Turn it all on
    for lamp in ['T', 'R']:
        for func in ['vis', 'uv']:
            time.sleep(0.2)
            lightsources.control(lamp=lamp, func=func, state=True, wait=False)

@app.route("/", methods=['GET', 'POST'])
def main():


    # Try loop to cause restart on error
    try:

        main_start = time.time()
            # Print time
        print('')
        print(datetime.datetime.now())

        # Get the post data
        if request.method == 'POST':
            request_data = request.form.to_dict()
            print(request_data)

            # If an empty dict:
            if request_data == {}:
                return 'True'

            command = request_data['command'].decode("utf-8")
            print('Command ' + '\033[0;32m' + command + '\033[0m' + ':')

            # If testing the instrument
            if command == 'test':
                lightsources.test(fast=True)
                print_time(main_start)
                return 'True'

            # If controlling the lamps
            if command == 'lamp':
                request_dict = literal_eval(request_data['state'].decode("utf-8"))
                lightsources.control(**request_dict)
                print_time(main_start)
                return 'True'

            # If setting stellarnet parameters
            if command == 'param':
                param_dict = literal_eval(request_data['state'].decode("utf-8"))
                spectrometers.set_config(**param_dict)
                print_time(main_start)
                return 'True'

            # If recording lambda
            if command == 'lambda':
                data = spectrometers.get_lambda()

                # Prepare the JSON response.
                response = jsonify({'data': data, 'err': ''})

                # Return the data to the client.
                print_time(main_start)
                return response

            # If recording data
            if command == 'read':

                # Request the data from the spectrometer.
                data = spectrometers.read()

                # Prepare the JSON response.
                response = jsonify({'data': data, 'err': ''})

                # Return the data to the client.
                print_time(main_start)
                return response

            # Raise an error for testing purposes.
            if command == 'fail':
                raise ValueError('I am now raising an error to initiate a reboot.')

            else:
                print('Type not caught.')
                print(request_data['command'])
                return 'Uh oh.'

        elif request.method == 'GET':
            print('GET method detected.')
            print_time(main_start)
            return "I was gonna tell a time travelling joke but you guys didn't like it."

    except Exception as e:
        print(e)
        print('The error printed above was caught on the server.  The server will now initiate a reboot.')
        os.system('sudo reboot')


def print_time(start_time):
    print('Request took ' + '\033[0;34m' + str(round(time.time() - start_time, 3)) + '\033[0m' + 's')

if __name__ == "__main__":

    # Initiate devices
    lightsources = stellarnet_lightsources()
    spectrometers = stellarnet_spectrometers()

    # Complete startup tests.
    # startup_tests()

    # Start server.
    app.run("::", port=5000)

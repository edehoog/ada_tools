# TCPIP Template

## Installation
Template for communicating with stations over TCP/IP.
To install:
```
pip install "git+https://gitlab.com/ada-chem/ada_tools.git#egg=ada_tools.tcpip_template&subdirectory=packages/tcpip_template"
```

## Server-side setup

### Opening a TCP port
The server needs to have an open port to communicate through. To open and configure a port on Windows:
1. Open `Control Panel`>`Windows Firewall`>`Advanced Settings`.
2. Click `Inbound Rules`>`New Rule`.
3. In the dialog, select `Port`. Click `Next`.
4. Select `TCP`, and choose a specific port number greater than 1024. Ports in the range 1024 and below are typically used for privileged applications. Click `Next`.
5. Click `Allow`. Click `Next`.
6. Setup the rule profile according to the network you wish to use the server/client on. Click `Next`.
7. Type in a sensible name, eg. `MyApplication1025`, where `1025` is your selected port number. Click `Finish`.

### Finding the server's public IP address
The client-side DNS doesn't know the computer name of the server-side computer. Therefore, the quickest and most sure-fire way to connect is to provide the IP address of the server directly. To find the server's IP address:
1. Google `What's my IP`. Cross your fingers.
2. Use this when starting the client in lieu of the server's computer name. Make sure to provide this as a string.

## Running the examples
PyCharm users can run `ada_tools/tcpip_template/test_client_server.py` after installing requirements.
A virtual environment is recommended so dependencies for other projects do not overlap.

Linux users can run `test.sh`, which will activate the virtual environment
assumed to be in `venv` of this directory level, run `test_client_server.py`,
and finally close the virtual environment.

Other users can attempt to run `test.sh`, for example Windows users with
Windows Subsystem for Linux can run `bash test.sh`.

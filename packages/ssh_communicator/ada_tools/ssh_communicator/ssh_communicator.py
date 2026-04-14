from pssh.clients import ParallelSSHClient
import logging

logger = logging.getLogger(__name__)


class SSHCommunicator:
    _hosts = []
    _username = []
    _password = []

    def __init__(self, host, username, password=None):
        self.output = None
        self.input = None

        if host not in SSHCommunicator._hosts:

            self.instance = len(SSHCommunicator._hosts)

            SSHCommunicator._hosts.append(host)
            SSHCommunicator._username.append(username)
            SSHCommunicator._password.append(password)
        else:
            self.instance = SSHCommunicator._hosts.index(host)

        self.logger = logger.getChild(SSHCommunicator.__name__)

        if password is None:
            self.logger.info(f'No password was given attempting to connect via SSH key to host {host}')
        else:
            self.logger.info(f'Using password to establish SSH connection to host {host}')

        self._tunnel = ParallelSSHClient([host], username, password)

    def send_command(self, command):
        """
        Function runs a command on host
        :param command:
        :return: output, input that can be interacted with
        """
        # self.output = self._tunnel.run_command(command)[SSHCommunicator._hosts[self.instance]]
        self.output = self._tunnel.run_command(command)[self.instance]
        self._tunnel.get_last_output(cmds=command)
        # self.logger.debug(f'//////////////////////////////// Output from the command:\n\n ')
        # for line in self.output.stdout:
        #     self.logger.debug(f'{line}')
        # self.logger.debug(f'\n\n /////////////////////////// End output from the command')
        self.input = self.output.stdin
        return self.output, self.input

    def send_input(self, string_input: str):
        string_input += '\n'
        self.input.write(string_input)
        # self.logger.debug(f'//////////////////////////////// Output from the command:\n\n ')
        # for line in self.output.stdout:
        #     self.logger.debug(f'{line}')
        # self.logger.debug(f'\n\n /////////////////////////// End output from the command')


if __name__ == '__main__':
    communicator = SSHCommunicator('raspberrypi', username='pi')
    communicator.send_command('sudo python3 /home/pi/artemis/rgb_loop_pi.py')

    while True:
        string_input = input()

        communicator.send_input(string_input)

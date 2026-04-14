from PyQt5 import QtCore, QtGui, QtWidgets
from ada_tools.ada_gui.ada_utilities_gui import Ui_MainWindow
import logging
import os
import sys
import time
from copy import deepcopy

logger = logging.getLogger(__name__)


class AdaUtilitiesGui(QtWidgets.QMainWindow):
    utility_finished_sig = QtCore.pyqtSignal()

    def __init__(self, name, action_list):
        super().__init__()
        self.logger = logger.getChild(self.__class__.__name__)
        self.gui = Ui_MainWindow()
        self.gui.setupUi(self)
        self.gui.retranslateUi(self)

        self.name = name
        self.action_list = action_list
        self.setWindowTitle(f'{self.name} - Utilities')
        self.busy = False
        self.current_utility = None
        self.current_button = None
        self.old_text = ''

        self.home_arm = {
            'state': -1,  # -1 is single state, 0,1 is toggle state - text label changes
            'action': self.action_list['HOME_ARM']
        }
        self.spin_coat_vac = {
            'state': 0,  # -1 is single state, 0,1 is toggle state - text label changes
            'text': ['Turn on \nSpin Coater \nVacuum', 'Turn off \nSpin Coater \nVacuum'],
            'action': self.action_list['SPIN_COAT_VAC']
        }
        self.close_gripper = {
            'state': 0,  # -1 is single state, 0,1 is toggle state - text label changes
            'text': ['Close Gripper', 'Open Gripper'],
            'action': self.action_list['CLOSE_GRIPPER']
        }
        self.gui.arm_button.clicked.connect(lambda: self.run_utility(self.home_arm, self.gui.arm_button))
        self.gui.gripper_button.clicked.connect(lambda: self.run_utility(self.close_gripper, self.gui.gripper_button))
        self.gui.spin_coater_vacuum_button.clicked.connect(lambda: self.run_utility(self.spin_coat_vac, self.gui.spin_coater_vacuum_button))

        if self.name == 'Zippleback':
            self.handler_vac = {
                'state': 0,  # -1 is single state, 0,1 is toggle state - text label changes
                'text': ['Turn on \nHandler \nVacuum', 'Turn off \nHandler \nVacuum'],
                'action': self.action_list['HANDLER_VACUUM']
            }
            self.gui.handler_vacuum_button.clicked.connect(lambda: self.run_utility(self.handler_vac, self.gui.handler_vacuum_button))
        elif self.name == 'Bismuth':
            self.spin_coater_lid = {
                'state': 0,  # -1 is single state, 0,1 is toggle state - text label changes
                'text': ['Open \nSpin Coater \nLid', 'Close \nSpin Coater \nLid'],
                'action': self.action_list['SPIN_COATER_LID']
            }
            self.rinse_pumps = {
                'state': -1,  # -1 is single state, 0,1 is toggle state - text label changes
                'action': self.action_list['RINSE_PUMPS']
            }
            self.gui.spin_coater_lid_button.clicked.connect(lambda: self.run_utility(self.spin_coater_lid, self.gui.spin_coater_lid_button))
            self.gui.rinse_button.clicked.connect(lambda: self.run_utility(self.rinse_pumps, self.gui.rinse_button))

        self.utility_finished_sig.connect(self.utility_finished)

    def run_utility(self, utility, button):
        if self.busy:
            return
        self.old_text = button.text()
        button.setText(self.old_text + '\nbusy')
        self.current_utility = utility
        self.current_button = button
        if utility['state'] != -1:
            utility['state'] = 1 if utility['state'] == 0 else 0

        if utility['action'] is not None:
            self.busy = True
            utility['action'](state=utility['state'])
        else:
            self.utility_finished_sig.emit()

    def utility_finished(self):
        self.busy = False
        if self.current_utility is not None:
            if self.current_utility['state'] == -1:
                self.current_button.setText(self.old_text)
            else:
                self.current_button.setText(self.current_utility['text'][self.current_utility['state']])


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = AdaUtilitiesGui(name='Bismuth', action_list={
        'HOME_ARM': None,
        'SPIN_COAT_VAC': None,
        'CLOSE_GRIPPER': None,
        'SPIN_COATER_LID': None,
        'RINSE_PUMPS': None,
    })
    MainWindow.show()
    sys.exit(app.exec_())

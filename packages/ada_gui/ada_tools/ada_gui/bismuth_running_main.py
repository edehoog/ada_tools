from PyQt5 import QtCore, QtGui, QtWidgets
from ada_tools.ada_gui.bismuth_gui_running import Ui_MainWindow
import logging
import os
import sys
import time
from copy import deepcopy

logger = logging.getLogger(__name__)


class BismuthRunningGui(QtWidgets.QMainWindow):

    start_spin_coat_sig = QtCore.pyqtSignal(dict)
    update_spin_coat_sig = QtCore.pyqtSignal()
    update_sample_sig = QtCore.pyqtSignal(object)
    set_deck_sig = QtCore.pyqtSignal(object)
    set_results_sig = QtCore.pyqtSignal(dict)
    set_current_action_sig = QtCore.pyqtSignal(str)

    def __init__(self, config):
        super().__init__()
        self.logger = logger.getChild(self.__class__.__name__)
        self.gui = Ui_MainWindow()
        self.gui.setupUi(self)
        self.gui.retranslateUi(self)

        self.setWindowTitle('Bismuth')
        self.deck = None
        self.config = deepcopy(config)
        self.timer = None

        self.config['LOGGING']['DICT_CONFIG']['filters']['console_filter'].pop("()")

        self.action_list = ('SETUP', ) + self.config['CONTROL'] + ('DATA PROCESSING', 'OPTIMIZATION')
        self.action_widgets = []
        for action in self.action_list:
            action_widget = QtWidgets.QLabel(action)
            self.gui.actions_groupbox.layout().addWidget(action_widget)
            self.action_widgets.append(action_widget)

        current_dir = os.path.dirname(__file__)
        pix_dir = os.path.join(current_dir, r'resources\Ada_filled_blue.png')
        icon_dir = os.path.join(current_dir, r'resources\Ada_filled_blue_icon.ico')
        pixmap = QtGui.QPixmap(pix_dir)
        icon = QtGui.QIcon(icon_dir)
        self.gui.ada_logo.setPixmap(pixmap)
        self.setWindowIcon(icon)

        self.gui.pause_button.clicked.connect(self.click_pause)
        self.paused = False
        self._profile_plot_ref = None
        self._dispense_plot_ref = None
        self._current_plot_ref = None

        self.current_text = self.gui.spincoat_progress.axes.text(0, 500,  str(0))
        self.dispense_text = None
        self.gui.spincoat_progress.axes.set_xlabel('time (s)')
        self.gui.spincoat_progress.axes.set_ylabel('angular velocity (rpm)')
        self.start_time = 0
        self.end_time = 0
        self.start_spin_coat_sig.connect(self.start_spin_coat)
        self.update_spin_coat_sig.connect(self.update_spin_coat)
        self.update_sample_sig.connect(self.update_sample)
        self.set_deck_sig.connect(self.set_deck)
        self.set_results_sig.connect(self.set_results)
        self.set_current_action_sig.connect(self.set_current_action)

        self.gui.config_tree.fill_item(self.gui.config_tree.invisibleRootItem(), self.config)
        self.gui.campaign_name.setText(self.config['PATHS']['CAMPAIGN_NAME'])
        self.gui.description.setText(self.config['CAMPAIGN']['DESCRIPTION'])
        self.gui.owner.setText(self.config['CAMPAIGN']['OWNER'])

    def set_deck(self, deck):
        self.deck = deck

    def set_results(self, results):

        for row_name, value in results.items():
            found = False
            for row in range(0, self.gui.sample_results.rowCount()):
                header = self.gui.sample_results.verticalHeaderItem(row)
                if header is not None and header.text() == row_name:
                    found = True
                    self.gui.sample_results.setItem(row, 0, QtWidgets.QTableWidgetItem(str(value)))
            if not found:
                self.gui.sample_results.insertRow(0)
                self.gui.sample_results.setVerticalHeaderItem(0, QtWidgets.QTableWidgetItem(row_name))
                self.gui.sample_results.setItem(0, 0, QtWidgets.QTableWidgetItem(str(value)))

    def set_current_action(self, action):
        current_action_widget = self.action_widgets[self.action_list.index(action)]
        for action_widget in self.action_widgets:
            if action_widget == current_action_widget:
                action_widget.setFrameShape(QtWidgets.QFrame.Box)
            else:
                action_widget.setFrameShape(QtWidgets.QFrame.NoFrame)

    def update_sample(self, sample):
        self.gui.sample_results.insertColumn(0)
        self.gui.sample_results.setHorizontalHeaderItem(0, QtWidgets.QTableWidgetItem(f'Sample {sample.sample_number}'))

        sample_dict = {}
        for k, v in sample.robot_parameters.requested.items():
            sample_dict[k] = v
        for k, v in sample.optimizer_parameters.requested.items():
            sample_dict[k] = v

        for row_name, value in sample_dict.items():
            found = False
            for row in range(0, self.gui.sample_results.rowCount()):
                header = self.gui.sample_results.verticalHeaderItem(row)
                if header is not None and header.text() == row_name:
                    found = True
                    self.gui.sample_results.setItem(row, 0, QtWidgets.QTableWidgetItem(str(value)))
            if not found:
                row = self.gui.sample_results.rowCount()
                self.gui.sample_results.insertRow(row)
                self.gui.sample_results.setVerticalHeaderItem(row, QtWidgets.QTableWidgetItem(row_name))
                self.gui.sample_results.setItem(row, 0, QtWidgets.QTableWidgetItem(str(value)))

    def click_pause(self):
        if self.deck is not None:
            if self.paused:
                self.paused = False
                self.gui.pause_button.setText("Pause")
                self.deck.robot.unpause_robot()
            else:
                self.paused = True
                self.gui.pause_button.setText("Resume")
                self.deck.robot.pause_robot()

    def start_spin_coat(self, profile):
        profile_x_ax = profile['time'][0:-1]
        profile_y_ax = profile['angular_velocity'][0:-1]
        dispense_x_ax = [profile['time'][-1], profile['time'][-1]]
        dispense_y_ax = [0, max(profile_y_ax)]
        current_x_ax = [0, 0]
        current_y_ax = [0, max(profile_y_ax)]
        self.end_time = max(profile_x_ax)

        if self._profile_plot_ref is None:
            profile_plot_refs = self.gui.spincoat_progress.axes.plot(profile_x_ax, profile_y_ax)
            self._profile_plot_ref = profile_plot_refs[0]

            dispense_plot_ref = self.gui.spincoat_progress.axes.plot(dispense_x_ax, dispense_y_ax)
            self._dispense_plot_ref = dispense_plot_ref[0]

            current_plot_ref = self.gui.spincoat_progress.axes.plot(current_x_ax, current_y_ax)
            self._current_plot_ref = current_plot_ref[0]

            self.dispense_text = self.gui.spincoat_progress.axes.text(profile['time'][-1],  max(profile_y_ax), profile['label'][-1])
        else:
            self._profile_plot_ref.set_xdata(profile_x_ax)
            self._profile_plot_ref.set_ydata(profile_y_ax)

            self._dispense_plot_ref.set_xdata(dispense_x_ax)
            self._dispense_plot_ref.set_ydata(dispense_y_ax)

            self._current_plot_ref.set_xdata(current_x_ax)
            self._current_plot_ref.set_ydata(current_y_ax)

            self.dispense_text.set_text(profile['label'][-1])
            self.dispense_text.set_position((profile['time'][-1], max(profile_y_ax)))
        self.gui.spincoat_progress.axes.set_xlim(-5, max(profile_x_ax) * 1.1)
        self.gui.spincoat_progress.axes.set_ylim(-5, max(profile_y_ax) * 1.1)
        self.gui.spincoat_progress.draw()
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_spin_coat)
        self.timer.start(10)
        self.start_time = time.time()

    def update_spin_coat(self):
        current_time = time.time() - self.start_time
        if current_time > self.end_time:
            self.timer.stop()
            return
        current_x_ax = [current_time, current_time]
        self._current_plot_ref.set_xdata(current_x_ax)
        self.current_text.set_position((current_time + 0.1, 500))
        self.current_text.set_text(str(int(current_time)))
        self.gui.spincoat_progress.draw()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = BismuthRunningGui(config={'CONTROL': ('a', 'b', 'c'), 'CAMPAIGN': {'OWNER': '', 'DESCRIPTION': ''}, 'PATHS': {'CAMPAIGN_NAME': ''}, 'LOGGING': {'DICT_CONFIG': {'filters': {'console_filter': {'()': ''}}}}})
    MainWindow.show()
    sys.exit(app.exec_())

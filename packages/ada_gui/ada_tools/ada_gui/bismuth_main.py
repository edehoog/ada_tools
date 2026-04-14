from PyQt5 import QtCore, QtGui, QtWidgets
from ada_tools.ada_gui.bismuth_gui_main import Ui_MainWindow
from ada_tools.ada_gui.toolbox.common_gui_elements import load_configuration_file, choose_experimental_folder, show_dialog_box
from ada_tools.ada_gui.user_config_gui_main import UserConfigGui
from ada_tools.ada_gui.transform_config_gui_main import TransformationGui

import logging
import os
import sys

logger = logging.getLogger(__name__)


class BismuthMainGui(QtWidgets.QMainWindow):

    def __init__(self, run_exp_callback, experiment_directory, default_path, combine_callback, config_module, base_path=None, initial_dir=None, task_list=None,):
        super().__init__()
        self.logger = logger.getChild(self.__class__.__name__)
        self.gui = Ui_MainWindow()
        self.gui.setupUi(self)
        self.gui.retranslateUi(self)

        self.setWindowTitle('Bismuth')
        self.experiment_directory = experiment_directory
        self.gui.experiment_name.setText(os.path.basename(os.path.normpath(self.experiment_directory)))
        config_module['PATH'] = self.experiment_directory
        self.first_time = True

        if base_path is None:
            base_path = os.path.dirname(__file__)
        if initial_dir is None:
            initial_dir = os.path.dirname(__file__)
        else:
            initial_dir = os.path.join(base_path, initial_dir)

        self.user_config_parameter_config = {}

        if task_list is None:
            self.action_list = ['MIX_CHEMICALS', 'SPIN_COAT', 'FLIR_CAMERA', 'ANNEAL_AND_COOL', 'SPECTROMETRY', 'CONDUCTIVITY']
        else:
            self.action_list = task_list
        self.monitor_list = ['RECORD_VIDEO', 'STREAM_VIDEO', 'MONGODB']

        current_dir = os.path.dirname(__file__)
        pix_dir = os.path.join(current_dir, r'resources\Ada_filled_blue.png')
        icon_dir = os.path.join(current_dir, r'resources\Ada_filled_blue_icon.ico')
        pixmap = QtGui.QPixmap(pix_dir)
        icon = QtGui.QIcon(icon_dir)
        self.gui.ada_logo.setPixmap(pixmap)
        self.setWindowIcon(icon)

        self.config_module = config_module
        self.combine_callback = combine_callback
        self.run_exp_callback = run_exp_callback
        self.base_path = base_path
        self.default_path = default_path
        self.config = None
        self.emulate_list = []
        self.basic_checkboxes = []
        self.load_module(first_time=True)

    def load_module(self, first_time=True):
        if self.config_module['CONFIG'] is None:
            self.config = load_configuration_file(module_name='temp_user_config', repeat=False, default=False, file_path=os.path.join(self.experiment_directory, 'user_config.py'))
            self.config = self.combine_callback(default=None, user=self.config)
            self.config_module['CONFIG'] = self.config

        else:
            self.config = self.config_module['CONFIG']
            config_status = self.config.get('USER_INVALID', None)
            if config_status is not None:
                self.config.pop('USER_INVALID')
                if config_status:
                    user_MainWindow = UserConfigGui(robot_name='Bismuth', base_path=self.base_path, default_path=self.default_path, experiment_directory=self.experiment_directory, task_list=self.action_list)
                    user_MainWindow.close_user.connect(self.run_transform)
                    user_MainWindow.setWindowModality(QtCore.Qt.ApplicationModal)
                    user_MainWindow.show()
                    return

        self.emulate_list = self.config['EMULATE'].keys()
        # setup of the tabs
        self.setup_basic_tab(first_time=first_time)

    def run_transform(self):
        trans_MainWindow = TransformationGui(robot_name='Bismuth', stock_list=[0, 1], experiment_directory=self.experiment_directory)
        trans_MainWindow.close_trans.connect(self.reload_config)
        trans_MainWindow.setWindowModality(QtCore.Qt.ApplicationModal)

        trans_MainWindow.show()

    def reload_config(self):
        if self.load_config(config_dir=self.experiment_directory):
            self.emulate_list = self.config['EMULATE'].keys()
            # setup of the tabs
            self.setup_basic_tab(first_time=self.first_time)

    def load_config(self, config_dir=None):
        if config_dir is None:
            config_dir = self.experiment_directory
        new_config = load_configuration_file(module_name='temp_user_config', repeat=False, default=False, file_path=os.path.join(config_dir, 'user_config.py'))
        if new_config is not None:
            self.config = self.combine_callback(default=None, user=new_config)
            self.experiment_directory = config_dir
            self.config_module['CONFIG'] = self.config
            self.config_module['PATH'] = self.experiment_directory
            return True
        else:
            return False

    def choose_new_config(self):
        config_dir = choose_experimental_folder(override_prompt=False, initial_dir=self.experiment_directory)
        if config_dir is not None:
            if os.path.isfile(os.path.join(config_dir, 'user_config.py')) and os.path.isfile(os.path.join(config_dir, 'transformations_config.py')):
                if self.load_config(config_dir=config_dir):
                    self.config_module['PATH'] = self.experiment_directory
                    self.gui.experiment_name.setText(os.path.basename(os.path.normpath(self.experiment_directory)))
                    self.emulate_list = self.config['EMULATE'].keys()
                    self.setup_basic_tab(first_time=False)
            else:
                show_dialog_box(dialog_type='alert', message='This is not a valid experimental folder.', title='Required files missing')

    def edit_config(self):
        user_MainWindow = UserConfigGui(robot_name='Bismuth', base_path=self.base_path, default_path=self.default_path, experiment_directory=self.experiment_directory, task_list=self.action_list)
        user_MainWindow.close_user.connect(self.reload_config)
        user_MainWindow.setWindowModality(QtCore.Qt.ApplicationModal)
        user_MainWindow.show()

    def edit_transformations(self):
        trans_MainWindow = TransformationGui(robot_name='Bismuth', stock_list=[0, 1], experiment_directory=self.experiment_directory)
        trans_MainWindow.setWindowModality(QtCore.Qt.ApplicationModal)
        trans_MainWindow.show()

    @staticmethod
    def delete_widget_from_container(widget, container):
        container.removeWidget(widget)
        widget.deleteLater()

    def setup_basic_tab(self, first_time=True):
        def setup_checkboxes(group_box, check_box_list, default_list):
            ret_items = []
            for check_box in check_box_list:
                monitor_item = QtWidgets.QCheckBox(f'{check_box}')
                monitor_item.setObjectName(f'{check_box}')
                monitor_item.setChecked(check_box in default_list)
                group_box.addRow('', monitor_item)
                ret_items.append(monitor_item)

            return ret_items

        if first_time:
            self.gui.action_source_list.addItems(self.action_list)
            self.gui.action_list.keyPressed.connect(self.gui.action_list.delete)
            self.gui.run_exp_button.clicked.connect(self.return_config)
            self.gui.choose_config.clicked.connect(self.choose_new_config)
            self.gui.edit_config.clicked.connect(self.edit_config)
            self.gui.edit_transform.clicked.connect(self.edit_transformations)
            self.first_time = False
        else:
            self.gui.action_list.clear()
            for widget in self.basic_checkboxes:
                try:  # the widget could be in either container
                    self.delete_widget_from_container(widget, self.gui.emulate_form)
                except:
                    pass
                try:
                    self.delete_widget_from_container(widget, self.gui.monitor_form)
                except:
                    pass
            self.basic_checkboxes = []

        self.gui.action_list.addItems(self.config['CONTROL'])

        self.basic_checkboxes += setup_checkboxes(self.gui.monitor_form, self.monitor_list,  [k for (k, v) in self.config['MONITORING'].items() if v])
        self.basic_checkboxes += setup_checkboxes(self.gui.emulate_form, self.emulate_list, [k for (k, v) in self.config['EMULATE'].items() if v])

        self.gui.campaign_description.setText(self.config['CAMPAIGN']['DESCRIPTION'])
        self.gui.campaign_owner.setText(self.config['CAMPAIGN']['OWNER'])
        self.gui.continue_campaign.setText(self.config['CAMPAIGN']['CONTINUE_CAMPAIGN'])

    def return_config(self):
        self.config['CAMPAIGN']['CONTINUE_CAMPAIGN'] = self.gui.continue_campaign.text()
        self.config['CAMPAIGN']['DESCRIPTION'] = self.gui.campaign_description.text()
        self.config['CAMPAIGN']['OWNER'] = self.gui.campaign_owner.text()

        for item_name in self.emulate_list:  # TODO find a better way to do this
            for checkbox in self.basic_checkboxes:
                if checkbox.objectName() == item_name:
                    self.config['EMULATE'][item_name] = checkbox.isChecked()
        for item_name in self.monitor_list:  # TODO find a better way to do this
            for checkbox in self.basic_checkboxes:
                if checkbox.objectName() == item_name:
                    self.config['MONITORING'][item_name] = checkbox.isChecked()
        self.config['CONTROL'] = tuple(x.text() for x in self.gui.action_list.findItems('*', QtCore.Qt.MatchWildcard))
        self.run_exp_callback()
        self.close()


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    exp_path = os.path.join(os.path.dirname(__file__), r'configuration/default')
    MainWindow = BismuthMainGui(experiment_directory=exp_path)
    MainWindow.show()
    sys.exit(app.exec_())

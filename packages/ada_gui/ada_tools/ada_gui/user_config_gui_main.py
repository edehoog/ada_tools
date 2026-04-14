from PyQt5 import QtCore, QtGui, QtWidgets
import tkinter as tk
from tkinter import filedialog
from ada_tools.ada_gui.user_config_gui import Ui_MainWindow
from ada_tools.ada_gui.transform_config_gui_main import TableDelegate
from ada_tools.ada_gui.toolbox.common_gui_elements import show_dialog_box, load_configuration_file, choose_experimental_folder
import logging
import os
import sys
import re


logger = logging.getLogger(__name__)
_translate = QtCore.QCoreApplication.translate


class TreeDelegate(QtWidgets.QItemDelegate):
    def createEditor(self, parent, option, index):
        for i in range(0, 20):
            data_type = index.data(i)
            print(f'{i}- {data_type}')

        if data_type == "<class 'int'>" or data_type == "<class 'float'>":
            widget = QtWidgets.QDoubleSpinBox(parent)
            widget.setMaximum(sys.float_info.max)
            widget.setMinimum(-sys.float_info.max)
            widget.setDecimals(5)
            return widget
        elif data_type == "<class 'dict'>":
            return QtWidgets.QItemDelegate.createEditor(parent, option, index)


class ValidateList(QtGui.QValidator):
    def __init__(self, parent):
        QtGui.QValidator.__init__(self, parent)

    def validate(self, s, pos):
        test_list_str = f'[{s}]'
        try:
            test_list = eval(test_list_str)
        except:
            return QtGui.QValidator.Invalid, s, pos
        if not isinstance(test_list, list):
            return QtGui.QValidator.Invalid, s, pos
        for item in test_list:
            if not isinstance(item, int) and not isinstance(item, float):
                return QtGui.QValidator.Invalid, s, pos
        return QtGui.QValidator.Acceptable, s, pos

    def fixup(self, s):
        test_list_str = f'[{s}]'
        try:
            test_list = eval(test_list_str)
        except:
            return s
        if not isinstance(test_list, list):
            return s
        for item in test_list:
            if not isinstance(item, int):
                return s
        return str(test_list)[1:-1]


class UserConfigGui(QtWidgets.QMainWindow):
    close_user = QtCore.pyqtSignal(str)

    def __init__(self, robot_name, default_path, base_path=None, initial_dir=None, experiment_directory="", task_list=None):
        super().__init__()
        self.logger = logger.getChild(self.__class__.__name__)
        self.gui = Ui_MainWindow()
        self.gui.setupUi(self)
        self.gui.retranslateUi(self)
        self.safe_to_save = False

        self.setWindowTitle('User Configuration')
        self.experiment_directory = experiment_directory
        if base_path is None:
            base_path = os.path.dirname(__file__)
        if initial_dir is None:
            initial_dir = os.path.dirname(__file__)
        else:
            initial_dir = os.path.join(base_path, initial_dir)

        default_path = os.path.join(base_path, default_path)

        self.gui.actionChoose_experimental_directory.triggered.connect(choose_experimental_folder)
        self.gui.actionImport_User_Config.triggered.connect(self.import_user_config)

        self.default_config = load_configuration_file(module_name='default_config', repeat=False, default=True, file_path=default_path)
        self.user_config_parameter_config = {}

        self.default_config.parameter_config['LOGGING']['DICT_CONFIG']['filters']['console_filter'].pop("()")
        self.control_config = self.default_config.control_config
        if task_list is None:
            self.action_list = ['MIX_CHEMICALS', 'SPIN_COAT', 'FLIR_CAMERA', 'ANNEAL_AND_COOL', 'SPECTROMETRY', 'CONDUCTIVITY']
        else:
            self.action_list = task_list
        self.monitor_list = ['RECORD_VIDEO', 'STREAM_VIDEO', 'MONGODB']
        self.emulate_list = self.default_config.control_config['EMULATE'].keys()
        self.optimizer_list = ['Ax', 'Phoenics', 'List']
        self.response_list = ['linear', 'custom']
        self.table_delegate = TableDelegate()
        self.tree_delegate = TreeDelegate()

        current_dir = os.path.dirname(__file__)
        icon_dir = os.path.join(current_dir, r'resources\Ada_filled_blue_icon.ico')
        icon = QtGui.QIcon(icon_dir)
        self.setWindowIcon(icon)

        self.phoenics_default = {
                "batch_size": 2,  # controls the explore/exploit behaviour
                "lambda_bounds": [-0.5, 1],
                "num_inference_iterations": 20000,
                "num_acquisition_samples": 200,
            }
        self.list_default = {
            "parameter_list": {
                'parameter_1': [0]
            },
            "transform": False
        }
        # initial setup of the tabs
        self.basic_checkboxes = []
        self.setup_basic_tab()
        self.setup_advanced_tab()
        if self.experiment_directory == "":
            self.choose_experimental_folder(override_prompt=True, initial_dir=initial_dir)
        else:
            self.import_user_config(file_path=os.path.join(self.experiment_directory, 'user_config.py'), override_prompt=True)
        self.safe_to_save = True

    def closeEvent(self, event):
        self.save_user_config()
        self.close_user.emit("")
        event.accept()

    @staticmethod
    def delete_widget_from_container(widget, container):
        container.removeWidget(widget)
        widget.deleteLater()

    def choose_experimental_folder_wrapper(self, override_prompt=False, initial_dir=None):
        if initial_dir is None:
            initial_dir = os.path.dirname(__file__) if self.experiment_directory == "" else self.experiment_directory
        new_directory = choose_experimental_folder(override_prompt=override_prompt, initial_dir=initial_dir)
        if new_directory is not None:
            self.experiment_directory = new_directory
            self.import_user_config(file_path=os.path.join(self.experiment_directory, 'user_config.py'), override_prompt=override_prompt)

    def import_user_config(self, file_path=None, override_prompt=False):
        if not override_prompt:
            if show_dialog_box(message="This will overwrite current values. Do you want to proceed?", title='Import Default Configuration File', dialog_type='prompt_cont') != QtWidgets.QMessageBox.Yes:
                return
        if not file_path:
            file_path = None
        config = load_configuration_file(module_name='user_config', repeat=False, default=False, file_path=file_path)
        if config is None:
            return
        self.safe_to_save = False
        self.control_config = config.control_config
        self.user_config_parameter_config = config.parameter_config
        self.setup_basic_tab(first_time=False)
        self.setup_advanced_tab(first_time=False)
        self.safe_to_save = True
        self.save_user_config()

    def setup_advanced_tab(self, first_time=True):
        if not first_time:
            self.gui.default_tree.clear()
            self.gui.config_tree.clear()
        else:
            self.gui.add_button.clicked.connect(self.clone_branch_partial)
            self.gui.remove_button.clicked.connect(self.remove_branch)
            self.gui.config_tree.itemChanged.connect(self.edited)

        self.gui.default_tree.fill_item(self.gui.default_tree.invisibleRootItem(), self.default_config.parameter_config)
        self.gui.config_tree.fill_item(self.gui.config_tree.invisibleRootItem(), self.user_config_parameter_config, global_editable=True)
        # self.gui.default_tree.setItemDelegate(self.tree_delegate)
        # self.gui.config_tree.setItemDelegate(self.tree_delegate)

    def remove_branch(self):
        old_save = self.safe_to_save
        self.safe_to_save = False
        self.gui.config_tree.remove_item()
        self.safe_to_save = old_save
        self.edited()

    def clone_branch(self):
        item = self.gui.default_tree.currentItem()
        if item is not None:
            top_parent = self.gui.default_tree.return_top_parent(item)
            cloned_item = top_parent.clone()
            self.gui.config_tree.insertTopLevelItem(self.gui.config_tree.topLevelItemCount(), cloned_item)

    def clone_branch_partial(self):
        old_save = self.safe_to_save
        self.safe_to_save = False
        item = self.gui.default_tree.currentItem()
        if item is not None:
            new_item = self.gui.default_tree.return_branch(item, None)
            self.gui.config_tree.graft_branch_to_tree(self.gui.config_tree, new_item)
            # self.gui.config_tree.insertTopLevelItem(self.gui.config_tree.topLevelItemCount(), new_item)
            self.gui.config_tree.set_children_editable()
        self.safe_to_save = old_save
        self.edited()

    def edited(self):
        self.save_user_config()

    def setup_basic_tab(self, first_time=True):
        def setup_checkboxes(group_box, check_box_list, default_list):
            ret_items = []
            for check_box in check_box_list:
                monitor_item = QtWidgets.QCheckBox(f'{check_box}')
                monitor_item.setObjectName(f'{check_box}')
                monitor_item.setChecked(check_box in default_list)
                monitor_item.stateChanged.connect(self.edited)
                group_box.addRow('', monitor_item)
                ret_items.append(monitor_item)

            return ret_items

        if first_time:
            self.gui.action_source_list.addItems(self.action_list)
            self.gui.action_list.itemChanged.connect(self.edited)
            self.gui.action_list.currentItemChanged.connect(self.edited)
            self.gui.action_list.keyPressed.connect(self.gui.action_list.delete)
            self.gui.campaign_description.textChanged.connect(self.edited)
            self.gui.campaign_owner.textChanged.connect(self.edited)
            self.gui.continue_campaign.textChanged.connect(self.edited)
            self.gui.OBJECTIVE.textChanged.connect(self.edited)
            self.gui.RESPONSE.activated.connect(self.edited)
            self.gui.lambda_bounds.setValidator(ValidateList(self.gui.lambda_bounds))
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

        self.gui.action_list.addItems(self.control_config['CONTROL'])

        self.basic_checkboxes += setup_checkboxes(self.gui.monitor_form, self.monitor_list, [k for (k, v) in self.control_config['MONITORING'].items() if v])
        self.basic_checkboxes += setup_checkboxes(self.gui.emulate_form, self.emulate_list, [k for (k, v) in self.control_config['EMULATE'].items() if v])

        self.gui.campaign_description.setText(self.control_config['CAMPAIGN']['DESCRIPTION'])
        self.gui.campaign_owner.setText(self.control_config['CAMPAIGN']['OWNER'])
        self.gui.continue_campaign.setText(self.control_config['CAMPAIGN']['CONTINUE_CAMPAIGN'])

        # set up data processing
        self.gui.OBJECTIVE.setText(self.control_config['CAMPAIGN']['DATA_PROCESSOR'].get('OBJECTIVE', ''))
        if first_time:
            self.gui.RESPONSE.addItems(self.response_list)
        self.gui.RESPONSE.setCurrentIndex(self.response_list.index(self.control_config['CAMPAIGN']['DATA_PROCESSOR'].get('RESPONSE', 'linear')))

        # set up optimizers
        if first_time:
            self.gui.optimizer_comboBox.addItems(self.optimizer_list)
            self.gui.optimizer_comboBox.currentIndexChanged.connect(lambda: self.switch_optimizer(combo_box=self.gui.optimizer_comboBox))
            self.gui.optimizer_comboBox.activated.connect(self.edited)
            self.gui.batch_size.valueChanged.connect(self.edited)
            self.gui.num_acquisition_samples.valueChanged.connect(self.edited)
            self.gui.num_inference_iterations.valueChanged.connect(self.edited)
            self.gui.lambda_bounds.textChanged.connect(self.edited)
            self.gui.number_parameters_spinBox.valueChanged.connect(self.change_parameters)
            self.gui.data_elements_spinBox.valueChanged.connect(self.change_data)
            self.gui.number_parameters_spinBox.setMinimum(1)
            self.gui.data_elements_spinBox.setMinimum(1)
            self.gui.transform.stateChanged.connect(self.edited)
            self.gui.parameter_list.itemChanged.connect(self.edited)

        else:
            self.gui.parameter_list.clearContents()
            self.gui.parameter_list.setRowCount(1)
            self.gui.parameter_list.setColumnCount(2)

        opt_phoenics = self.control_config['CAMPAIGN']['OPTIMIZER'].get('Phoenics')
        opt_list = self.control_config['CAMPAIGN']['OPTIMIZER'].get('List')
        opt_Ax = self.control_config['CAMPAIGN']['OPTIMIZER'].get('Ax')

        # use phoenics if it is set or if neither phoenix or list are set
        use_phoenics = False
        use_Ax = False
        if opt_phoenics is None:
            opt_phoenics = self.phoenics_default
        else:
            use_phoenics = True

        if opt_list is None:
            opt_list = self.list_default
            use_phoenics = True
        if opt_Ax is not None:
            use_Ax = True
            use_phoenics = False
        if use_phoenics:
            self.gui.optimizer_comboBox.setCurrentIndex(self.optimizer_list.index('Phoenics'))
            self.gui.phoenics_groupBox.setEnabled(True)
            self.gui.list_groupBox.setEnabled(False)
        elif use_Ax:
            self.gui.optimizer_comboBox.setCurrentIndex(self.optimizer_list.index('Ax'))
            self.gui.phoenics_groupBox.setEnabled(False)
            self.gui.list_groupBox.setEnabled(False)
        else:
            self.gui.optimizer_comboBox.setCurrentIndex(self.optimizer_list.index('List'))
            self.gui.phoenics_groupBox.setEnabled(False)
            self.gui.list_groupBox.setEnabled(True)

        # Phoenics
        self.gui.batch_size.setValue(opt_phoenics.get('batch_size', 0))
        self.gui.lambda_bounds.setText(re.sub('\[|\]', '', str(opt_phoenics.get('lambda_bounds', ''))))
        self.gui.num_inference_iterations.setValue(opt_phoenics.get('num_inference_iterations', 0))
        self.gui.num_acquisition_samples.setValue(opt_phoenics.get('num_acquisition_samples', 0))

        # List
        self.gui.transform.setChecked(opt_list.get('transform', False))
        try:
            number_of_parameters = len(opt_list['parameter_list'].keys())
            if number_of_parameters < 1:
                number_of_parameters = 1
            self.gui.number_parameters_spinBox.setValue(number_of_parameters)
            self.gui.parameter_list.setRowCount(number_of_parameters)
        except Exception as e:
            raise e
        try:
            number_of_parameters = len(list(opt_list['parameter_list'].values())[0])
            if number_of_parameters < 1:
                number_of_parameters = 1
            self.gui.data_elements_spinBox.setValue(number_of_parameters)
            self.gui.parameter_list.setColumnCount(number_of_parameters + 1)
        except Exception as e:
            raise e
        try:
            row_count = 0
            for parameter_name, parameter_list in (opt_list['parameter_list'].items()):
                self.gui.parameter_list.setItem(row_count, 0, QtWidgets.QTableWidgetItem(f'{parameter_name}'))
                col_count = 1
                for value in parameter_list:
                    self.gui.parameter_list.setItem(row_count, col_count, QtWidgets.QTableWidgetItem(f'{value}'))
                    col_count += 1
                row_count += 1
        except Exception as e:
            raise e
        for i in range(1, self.gui.parameter_list.columnCount()):
            self.gui.parameter_list.setItemDelegateForColumn(i, self.table_delegate)

    def switch_optimizer(self, combo_box):
        new_opt = combo_box.currentText()
        if new_opt == 'Phoenics':
            self.gui.optimizer_comboBox.setCurrentIndex(self.optimizer_list.index('Phoenics'))
            self.gui.phoenics_groupBox.setEnabled(True)
            self.gui.list_groupBox.setEnabled(False)
        elif new_opt == 'List':
            self.gui.optimizer_comboBox.setCurrentIndex(self.optimizer_list.index('List'))
            self.gui.phoenics_groupBox.setEnabled(False)
            self.gui.list_groupBox.setEnabled(True)
        elif new_opt == 'Ax':
            self.gui.optimizer_comboBox.setCurrentIndex(self.optimizer_list.index('Ax'))
            self.gui.phoenics_groupBox.setEnabled(False)
            self.gui.list_groupBox.setEnabled(False)

    def change_parameters(self, num_parameters):
        old_save = self.safe_to_save
        self.safe_to_save = False
        table = self.gui.parameter_list
        current_rows = table.rowCount()
        current_cols = table.columnCount()
        if num_parameters > current_rows:
            table.insertRow(current_rows)
            table.setItem(current_rows, 0, QtWidgets.QTableWidgetItem(f'parameter_{current_rows+1}'))
            for i in range(1, current_cols):
                table.setItem(current_rows, i, QtWidgets.QTableWidgetItem('0'))
        elif num_parameters < current_rows:
            table.removeRow(current_rows-1)
        self.safe_to_save = old_save
        self.edited()

    def change_data(self, num_data):
        old_save = self.safe_to_save
        self.safe_to_save = False
        table = self.gui.parameter_list
        current_rows = table.rowCount()
        current_cols = table.columnCount()
        if num_data > current_cols - 1:
            table.insertColumn(current_cols)
            table.setHorizontalHeaderItem(current_cols, QtWidgets.QTableWidgetItem(f'data_{current_cols}'))
            for i in range(0, current_rows):
                item = QtWidgets.QTableWidgetItem('0')
                table.setItem(i, current_cols, item)
                table.setItemDelegateForColumn(current_cols, self.table_delegate)
        elif num_data < current_cols - 1:
            table.removeColumn(current_cols - 1)
        self.safe_to_save = old_save
        self.edited()

    def save_user_config(self):
        if not self.safe_to_save:
            return
        file_path = os.path.join(self.experiment_directory, 'user_config.py')
        if file_path == '':
            logger.debug('file not set')
            return
        if file_path[-3:] != '.py':
            file_path = file_path + '.py'
        with open(file_path, 'w') as export_file:
            export_file.write('# Controls the actions of the robot\n')
            export_file.write('control_config = {\n')
            export_file.write('\t# data options, primarily for testing purposes\n')
            export_file.write('\t"CAMPAIGN": {\n')
            export_file.write(f'\t\t"DESCRIPTION": "{self.gui.campaign_description.text()}",\n')
            export_file.write(f'\t\t"OWNER": "{self.gui.campaign_owner.text()}",\n')
            export_file.write('\t\t"OPTIMIZER": {\n')
            if self.gui.optimizer_comboBox.currentText() == "Phoenics":
                export_file.write('\t\t\t"Phoenics": {\n')
                for child in self.gui.phoenics_groupBox.children():
                    obname = child.objectName()
                    if isinstance(child, QtWidgets.QSpinBox):
                        export_file.write(f'\t\t\t\t"{child.objectName()}": {child.text()},\n')
                    elif isinstance(child, QtWidgets.QLineEdit):
                        obtxt = child.text()
                        export_file.write(f'\t\t\t\t"{child.objectName()}": [{child.text()}],\n')
            elif self.gui.optimizer_comboBox.currentText() == "Ax":
                export_file.write('\t\t\t"Ax": {\n')
            elif self.gui.optimizer_comboBox.currentText() == "List":
                export_file.write('\t\t\t"List": {\n')
                for child in self.gui.list_groupBox.children():
                    if isinstance(child, QtWidgets.QCheckBox):
                        export_file.write(f'\t\t\t\t"{child.objectName()}": {str(child.isChecked())},\n')
                    elif isinstance(child, QtWidgets.QTableWidget):
                        export_file.write(f'\t\t\t\t"{child.objectName()}": {{\n')
                        for i in range(0, child.rowCount()):
                            export_file.write(f'\t\t\t\t\t"{child.item(i,0).text()}": [')
                            for j in range(1, child.columnCount()):
                                export_file.write(f'{child.item(i,j).text()}, ')
                            export_file.write('],\n')
                        export_file.write('\t\t\t\t},\n')

            export_file.write('\t\t\t},\n')
            export_file.write('\t\t},\n')
            export_file.write('\t\t"DATA_PROCESSOR": {\n')
            for child in self.gui.data_processor_groupBox.children():
                if isinstance(child, QtWidgets.QLineEdit):
                    export_file.write(f'\t\t\t"{child.objectName()}": "{child.text()}",\n')
                elif isinstance(child, QtWidgets.QComboBox):
                    export_file.write(f'\t\t\t"{child.objectName()}": "{child.currentText()}",\n')
            export_file.write('\t\t},\n')

            export_file.write(f'\t\t"CONTINUE_CAMPAIGN": "{self.gui.continue_campaign.text()}",\n')
            export_file.write('\t},\n')

            export_file.write('\t"EMULATE": {\n')
            for item_name in self.emulate_list:  # TODO find a better way to do this
                for checkbox in self.basic_checkboxes:
                    if checkbox.objectName() == item_name:
                        export_file.write(f'\t\t"{item_name}": {str(checkbox.isChecked())},\n')
            export_file.write('\t},\n')

            export_file.write('\t"MONITORING": {\n')
            for item_name in self.monitor_list:  # TODO find a better way to do this
                for checkbox in self.basic_checkboxes:
                    if checkbox.objectName() == item_name:
                        export_file.write(f'\t\t"{item_name}": {str(checkbox.isChecked())},\n')
            export_file.write('\t},\n')

            export_file.write('\t"CONTROL": (\n')
            export_file.write('\t\t# Order is important for some operations!\n')
            for i in range(0, self.gui.action_list.count()):
                item = self.gui.action_list.item(i)
                export_file.write(f'\t\t"{item.text()}",\n')

            export_file.write('\t),\n')

            export_file.write('}\n')

            # save parameter_config
            config_list = self.gui.config_tree.return_tree_as_list()
            export_file.write('parameter_config = {\n')
            for line in config_list:
                export_file.write(line)
            export_file.write('}\n')


if __name__ == "__main__":

    app = QtWidgets.QApplication(sys.argv)
    MainWindow = UserConfigGui(default_path=r'configuration\default\default_config.py')
    MainWindow.show()
    sys.exit(app.exec_())

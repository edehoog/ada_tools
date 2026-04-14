from PyQt5 import QtCore, QtGui, QtWidgets
import tkinter as tk
from tkinter import filedialog
from ada_tools.ada_gui.transform_config_gui import Ui_MainWindow
from ada_tools.ada_gui.toolbox.common_gui_elements import show_dialog_box
from copy import copy
import time
import ast
import logging
import sys
import os

logger = logging.getLogger(__name__)
_translate = QtCore.QCoreApplication.translate


def split_value_from_units(input_string):
    if input_string == '':
        return '', ''

    value = ''
    units = ''
    number_mode = True
    for character in input_string:
        if number_mode and (character.isdigit() or character == '.'):
            value += character
        else:
            number_mode = False
        if not number_mode:
            units += character
    if units[0] == ' ':
        units = units[1:]
    return value, units


class TableDelegate(QtWidgets.QItemDelegate):
    def createEditor(self, parent, option, index):
        widget = QtWidgets.QDoubleSpinBox(parent)
        widget.setMaximum(sys.float_info.max)
        widget.setMinimum(-sys.float_info.max)
        widget.setDecimals(5)

        return widget


class ValidateValueUnits(QtGui.QValidator):
    def __init__(self, parent):
        QtGui.QValidator.__init__(self, parent)

    def validate(self, s, pos):
        value, units = split_value_from_units(s)
        if value is None or value == '':
            return QtGui.QValidator.Intermediate, s, pos
        return QtGui.QValidator.Acceptable, s, pos

    def fixup(self, s):
        return '0' + s


class ValidateIndex(QtGui.QValidator):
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
            if not isinstance(item, int):
                return QtGui.QValidator.Invalid, s, pos
        if len(test_list) != len(set(test_list)):
            return QtGui.QValidator.Intermediate, s, pos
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
        return str(set(test_list))[1:-1]


class TransformationGui(QtWidgets.QMainWindow):
    close_trans = QtCore.pyqtSignal(str)

    def __init__(self, robot_name, experiment_directory="", stock_list=None):
        super().__init__()
        self.logger = logger.getChild(self.__class__.__name__)

        self.gui = Ui_MainWindow()
        self.gui.setupUi(self)
        self.gui.retranslateUi(self)

        self.robot_name = robot_name
        self.current_transform = None
        self.experiment_directory = experiment_directory

        self.setWindowTitle('Transformation Configuration')

        choose_dir_action = QtWidgets.QAction('&Choose experimental directory', self)
        choose_dir_action.triggered.connect(self.choose_experimental_folder)

        load_action = QtWidgets.QAction('&Import', self)
        load_action.triggered.connect(self.import_transformation)

        self.gui.tabWidget.currentChanged.connect(self.tab_changed)
        # flag set to True if the forward or reverse transformation functions have been changed by the user - once true these functions will no longer auto update
        self.f_changed = False
        self.r_changed = False
        self.suppress_change = False  # flag to avoid the auto-updates from triggering the changed flag
        self.f_text = 'return {\n'
        self.r_text = 'return {\n'

        menubar = self.menuBar()
        filemenu = menubar.addMenu('&File')
        filemenu.addAction(choose_dir_action)
        filemenu.addAction(load_action)

        if robot_name == 'Bismuth':
            self.gui.rparam_stock_tray_label.setText('Pump number')

        current_dir = os.path.dirname(__file__)
        pix_dir = os.path.join(current_dir, r'resources\Ada_filled_blue.png')
        icon_dir = os.path.join(current_dir, r'resources\Ada_filled_blue_icon.ico')
        pixmap = QtGui.QPixmap(pix_dir)
        icon = QtGui.QIcon(icon_dir)

        self.gui.ada_logo.setPixmap(pixmap)
        self.gui.ada_logo2.setPixmap(pixmap)
        self.gui.ada_logo3.setPixmap(pixmap)
        self.setWindowIcon(icon)

        self.gui.forward_transformation_box.setTabStopDistance(40)
        self.gui.reverse_transformation_box.setTabStopDistance(40)
        self.default_units = {
            'concentration': 'mg/mL',
            'molar_weight': 'mg',
            'density': 'g/cm^3'
        }

        if stock_list is None:
            self.stock_trays = ['stock_tray']
        else:
            self.stock_trays = stock_list
        self.rparam_types = ['chemical', 'robot_parameter']

        self.comparison_operators = ['<=', '>=']

        # these dictionaries link the form objects with the proper data field
        self.rparam_form_objects = {
            'lineEdit': [('rparam_parameter_name', 'parameter_name'), ('rparam_min', 'min'),
                         ('rparam_max', 'max'), ('rparam_units', 'units'), ('rparam_index', 'index'), ('rparam_MW', 'molar_weight'),
                         ('rparam_concentration', 'concentration'), ('rparam_solvent_density', 'density')],
            'comboBox': [('rparam_stock_tray', 'stock_tray_name'), ('rparam_type', 'type')]}

        self.oparam_form_objects = {
            'lineEdit': [('oparam_display_name', 'display_name'), ('oparam_min', 'minimum'),
                         ('oparam_max', 'maximum')],
            'comboBox': []}

        self.obparam_form_objects = {
            'lineEdit': [('obparam_name', 'parameter_name'), ('obparam_bound', 'bound')],
            'comboBox': [('obparam_operator', 'operator')]}

        # stores the robot and optimizer paramaters
        self.rparams = []
        self.oparams = []
        self.obparams = []
        self.current_rparam_id = 0
        self.current_oparam_id = 0
        self.current_obparam_id = 0

        # initial setup of the tabs
        self.last_tab = 0
        self.setup_rparameters_tab()
        self.setup_oparameters_tab()
        self.setup_obparameters_tab()
        self.setup_transformations_tab()
        self.setup_testing_tab()

        if self.experiment_directory == "":
            self.choose_experimental_folder(override_prompt=True)
        else:
            self.import_transformation(file_path=os.path.join(self.experiment_directory, 'transformations_config.py'))

    def closeEvent(self, event):
        self.update_transformation_tab_return()
        self.save_transformation()
        self.close_trans.emit("")
        event.accept()

    def run_test(self):
        """
        runs a test of the forward and reverse transformation functions
        :return:
        """
        test_number = int(self.gui.test_run_combo.currentText()[-1])  # gets test number from combo box

        # define constants that have been automatically generated and stored in constant_list widget
        constants = self.gui.constant_list.toPlainText()
        constant_list = []
        lines = constants.splitlines(keepends=True)
        for line in lines:
            constant_list.append('\t' + line)
        constants = ''.join(constant_list)

        def return_transformation(transformation_body, transformation_header):
            """
            returns a properly formatted transformation function that exec can handle - will also add constants to the function
            :param transformation_body: the body of the function - one tab will be added in front of every line
            :param transformation_header: the header of the function
            :return: see above
            """
            lines = transformation_body.toPlainText().splitlines(keepends=True)
            code_block = []
            for line in lines:
                code_block.append('\t' + line)
            code_block = ''.join(code_block)
            header = transformation_header.text() + ':\n'
            return header + constants + code_block

        def return_parameters(transformation_header):
            """
            returns the value of the parameters in transformation_header that is stored in test_table
            :param transformation_header: properly formatted function header - note must follow pep8 guidelines
            :return: dict of the parameters and values
            """
            parameters = {}
            params = [p.split(')')[0] for p in transformation_header.text().split('(') if ')' in p][0].split(', ')  # looks for parameters in header formatted like def header(p1, p2, p3,)

            for param in params:
                for i in range(0, self.gui.test_table.rowCount()):
                    name = self.gui.test_table.item(i, 0)
                    name = "" if name is None else name.text()
                    value = self.gui.test_table.item(i, test_number)
                    value = "0" if value is None else value.text()
                    if name != "" and name == param:
                        parameters[name] = float(value)
            return parameters

        def find_row(parameter_box, parameter):
            """
            in a given table widget, return the row that the parameter is in
            :param parameter_box: widget to search
            :param parameter: the parameter to search for
            :return: row number (0 index)
            """
            for i in range(0, parameter_box.rowCount()):
                name = parameter_box.item(i, 0)
                name = "" if name is None else name.text()
                if name == parameter:
                    return i
            return None

        def update_parameter(parameter_box, parameter_value, row, col):
            """
            updates the cell in the parameter_box table widget at row, col to parameter value
            :param parameter_box: the table to update
            :param parameter_value: the value to update to
            :param row:
            :param col:
            :return:
            """
            item = parameter_box.item(row, col)
            if item is None:
                new_item = QtWidgets.QTableWidgetItem()
                new_item.setText(f'{parameter_value:.5f}')
                parameter_box.setItem(row, col, new_item)
            else:
                item.setText(f'{parameter_value:.5f}')

        # define forward Transformation
        f_transform = return_transformation(transformation_body=self.gui.forward_transformation_box, transformation_header=self.gui.transformations_flabel)
        try:
            exec(f_transform)
        except:
            show_dialog_box(str(sys.exc_info()), 'Error in Forward Transformation', dialog_type='alert')
            return

        # define reverse Transformation
        r_transform = return_transformation(transformation_body=self.gui.reverse_transformation_box, transformation_header=self.gui.transformations_rlabel)
        try:
            exec(r_transform)
        except:
            show_dialog_box(str(sys.exc_info()), 'Error in Reverse Transformation', dialog_type='alert')
            return

        # find parameter values
        f_parameters = return_parameters(transformation_header=self.gui.transformations_flabel)
        r_parameters = return_parameters(transformation_header=self.gui.transformations_rlabel)

        # runs the transformations with the proper parameters and stores the results in a global variable
        try:
            exec('global f_results\nf_results=(forward_transformations(**f_parameters))')
        except:
            show_dialog_box(str(sys.exc_info()), 'Error in Forward Transformation', dialog_type='alert')
            return
        try:
            exec('global r_results\nr_results=(reverse_transformations(**r_parameters))')
        except:
            show_dialog_box(str(sys.exc_info()), 'Error in Reverse Transformation', dialog_type='alert')
            return

        # join the results into a single dictionary - ignore pycharm error hinting
        total_results = f_results
        total_results.update(r_results)

        # parse the results and fill out the forward and reverse table widgets to display the results
        for key, actual_value in total_results.items():
            expected_value = r_parameters[key]  # r_parameters stores all parameters, even the forward ones
            row = find_row(self.gui.rparam_table, key)
            if row is None:  # if the key can't be found in robot parameters, it will be found in optimizer parameters
                row = find_row(self.gui.oparam_table, key)
                update_parameter(parameter_box=self.gui.oparam_table, parameter_value=expected_value, row=row, col=1)
                update_parameter(parameter_box=self.gui.oparam_table, parameter_value=actual_value, row=row, col=2)
            else:
                update_parameter(parameter_box=self.gui.rparam_table, parameter_value=expected_value, row=row, col=1)
                update_parameter(parameter_box=self.gui.rparam_table, parameter_value=actual_value, row=row, col=2)

    def update_transformation_tab_return(self):
        if not self.f_changed:
            self.suppress_change = True
            self.gui.forward_transformation_box.setPlainText(self.f_text + '}')
        if not self.r_changed:
            self.suppress_change = True
            self.gui.reverse_transformation_box.setPlainText(self.r_text + '}')

    def tab_changed(self, selected_index):
        """
        called whenever the user switches tabs
        :param selected_index: the tab being switched to
        :return:
        """
        def update_parameter_tables(parameters, tables):
            for table in tables:
                for param in parameters:
                    current_row = table.rowCount()
                    table.insertRow(current_row)
                    new_item = QtWidgets.QTableWidgetItem()
                    new_item.setText(param['parameter_name'])
                    new_item.setFlags(QtCore.Qt.NoItemFlags)
                    table.setItem(current_row, 0, new_item)
        if selected_index == 3:  # the transformation tab - auto-updates the forward and reverse transformation functions
            self.update_transformation_tab_return()
        elif selected_index == 4:  # the testing tab
            # clear and rebuild the testing tables - this is the easy way, but does destroy any testing data sets TODO update these tables only if needed
            self.gui.rparam_table.setRowCount(0)
            self.gui.oparam_table.setRowCount(0)
            self.gui.test_table.setRowCount(0)
            update_parameter_tables(self.rparams, [self.gui.rparam_table, self.gui.test_table])
            update_parameter_tables(self.oparams, [self.gui.oparam_table, self.gui.test_table])
        if self.last_tab == 3:
            self.save_transformation()
        self.last_tab = selected_index

    def return_new_rparam(self):
        new_rparam = {
            'id': self.current_rparam_id,
            'type': self.rparam_types[0],
            'parameter_name': f'new_parameter_{self.current_rparam_id}',
            'min': '',
            'max': '',
            'units': '',
            'stock_tray_name': self.stock_trays[0],
            'index': '0',
            'concentration': '0 ' + self.default_units['concentration'],
            'molar_weight': '0 ' + self.default_units['molar_weight'],
            'density': '0 ' + self.default_units['density']
        }
        return copy(new_rparam)

    def return_updated_rparam(self):
        updated_rparam = {
            'type': self.rparam_types[self.gui.rparam_type.currentIndex()],
            'parameter_name': self.gui.rparam_parameter_name.text(),
            'min': self.gui.rparam_min.text(),
            'max': self.gui.rparam_max.text(),
            'units': self.gui.rparam_units.text(),
            'stock_tray_name': self.stock_trays[self.gui.rparam_stock_tray.currentIndex()],
            'index': self.gui.rparam_index.text(),
            'concentration': self.gui.rparam_concentration.text(),
            'molar_weight': self.gui.rparam_MW.text(),
            'density': self.gui.rparam_solvent_density.text()
        }
        return copy(updated_rparam)

    def return_new_oparam(self):
        new_oparam = {
            'id': self.current_oparam_id,
            'parameter_name': f'x{self.current_oparam_id}',
            'display_name': '',
            'minimum': '0',
            'maximum': '1',
        }
        return copy(new_oparam)

    def return_updated_oparam(self):
        updated_oparam = {
            'parameter_name': self.gui.oparam_lable.text(),
            'minimum': self.gui.oparam_min.text(),
            'maximum': self.gui.oparam_max.text(),
        }
        return copy(updated_oparam)

    def return_new_obparam(self):
        new_obparam = {
            'id': self.current_obparam_id,
            'parameter_name': f'new_objective_{self.current_obparam_id}',
            'operator': self.comparison_operators[0],
            'bound': '0',
        }
        return copy(new_obparam)

    def return_updated_obparam(self):
        updated_obparam = {
            'parameter_name': self.gui.obparam_name.text(),
            'operator': self.comparison_operators[self.gui.obparam_operator.currentIndex()],
            'bound': self.gui.obparam_bound.text(),
        }
        return copy(updated_obparam)

    def setup_rparameters_tab(self):
        item_name = 'parameter_name'
        listbox = self.gui.rparams_list_widget
        new_item = self.return_new_rparam
        updated_item = self.return_updated_rparam
        form_objects = self.rparam_form_objects
        form_label = self.gui.rparam_lable
        button_list = [self.gui.rparams_list_add_button, self.gui.rparams_list_delete_button]
        lineddit_list = [self.gui.rparam_parameter_name, self.gui.rparam_min, self.gui.rparam_max, self.gui.rparam_units, self.gui.rparam_index, self.gui.rparam_MW, self.gui.rparam_concentration, self.gui.rparam_solvent_density]
        robot_widgets = [self.gui.rparam_min, self.gui.rparam_max, self.gui.rparam_units]
        chemical_widgets = [self.gui.rparam_stock_tray, self.gui.rparam_index, self.gui.rparam_MW, self.gui.rparam_concentration, self.gui.rparam_solvent_density]

        self.gui.rparam_type.setEnabled(False)
        self.gui.rparam_stock_tray.setEnabled(False)

        self.gui.rparam_type.addItems(self.rparam_types)
        self.gui.rparam_stock_tray.addItems([str(x) for x in self.stock_trays])
        self.gui.rparam_type.activated.connect(lambda: self.update_listbox(listbox=listbox,
                                                                           updated_item=updated_item(),
                                                                           item_name=item_name,
                                                                           form_label=form_label))
        self.gui.rparam_type.currentIndexChanged['QString'].connect(lambda currentIndex: self.disable_rwidget(currentIndex, robot_widgets=robot_widgets, chemical_widgets=chemical_widgets))

        self.gui.rparam_stock_tray.activated.connect(lambda: self.update_listbox(listbox=listbox,
                                                                                 updated_item=updated_item(),
                                                                                 item_name=item_name,
                                                                                 form_label=form_label))

        # validation
        float_list = [self.gui.rparam_min, self.gui.rparam_max]
        float_unit_list = [self.gui.rparam_MW, self.gui.rparam_concentration, self.gui.rparam_solvent_density]

        for widget in float_list:
            widget.setValidator(QtGui.QDoubleValidator())

        for widget in float_unit_list:
            widget.setValidator(ValidateValueUnits(widget))

        self.gui.rparam_index.setValidator(ValidateIndex(self.gui.rparam_index))

        self.setup_tab(button_list=button_list, lineddit_list=lineddit_list, listbox=listbox, item_name=item_name, new_item=new_item, updated_item=updated_item, form_objects=form_objects, form_label=form_label)

    @staticmethod
    def disable_rwidget(currentIndex, robot_widgets, chemical_widgets):
        if currentIndex == "robot_parameter":
            for widget in robot_widgets:
                widget.setEnabled(True)
            for widget in chemical_widgets:
                widget.setEnabled(False)
        elif currentIndex == "chemical":
            for widget in robot_widgets:
                widget.setEnabled(False)
            for widget in chemical_widgets:
                widget.setEnabled(True)

    def setup_oparameters_tab(self):
        item_name = 'parameter_name'
        listbox = self.gui.oparams_list_widget
        new_item = self.return_new_oparam
        updated_item = self.return_updated_oparam
        form_objects = self.oparam_form_objects
        form_label = self.gui.oparam_lable
        button_list = [self.gui.oparams_list_add_button, self.gui.oparams_list_delete_button]
        lineddit_list = [self.gui.oparam_display_name, self.gui.oparam_min, self.gui.oparam_max]

        self.setup_tab(button_list=button_list, lineddit_list=lineddit_list, listbox=listbox, item_name=item_name, new_item=new_item, updated_item=updated_item, form_objects=form_objects, form_label=form_label)

        # validation
        float_list = [self.gui.oparam_min, self.gui.oparam_max]

        for widget in float_list:
            widget.setValidator(QtGui.QDoubleValidator())

    def setup_obparameters_tab(self):
        item_name = 'parameter_name'
        listbox = self.gui.obparams_list_widget
        new_item = self.return_new_obparam
        updated_item = self.return_updated_obparam
        form_objects = self.obparam_form_objects
        form_label = self.gui.obparam_lable
        button_list = [self.gui.obparams_list_add_button, self.gui.obparams_list_delete_button]
        lineddit_list = [self.gui.obparam_name, self.gui.obparam_bound]

        self.gui.obparam_operator.addItems(self.comparison_operators)
        self.gui.obparam_operator.activated.connect(lambda: self.update_listbox(listbox=listbox,
                                                                                updated_item=updated_item(),
                                                                                item_name=item_name,
                                                                                form_label=form_label))
        self.setup_tab(button_list=button_list, lineddit_list=lineddit_list, listbox=listbox, item_name=item_name, new_item=new_item, updated_item=updated_item, form_objects=form_objects, form_label=form_label)

        # validation
        float_list = [self.gui.obparam_bound]

        for widget in float_list:
            widget.setValidator(QtGui.QDoubleValidator())

    def setup_transformations_tab(self):
        self.gui.forward_transformation_box.textChanged.connect(self.forward_transformation_box_changed)
        self.gui.reverse_transformation_box.textChanged.connect(self.reverse_transformation_box_changed)

    def setup_testing_tab(self):
        self.gui.rparam_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.gui.test_run_combo.addItems(['Test-1', 'Test-2', 'Test-3', 'Test-4'])
        self.gui.test_run_button.clicked.connect(self.run_test)
        self.gui.test_table.setItemDelegate(TableDelegate())

    def forward_transformation_box_changed(self):
        if not self.suppress_change:
            self.f_changed = True
            self.logger.debug('Forward transformation box edited')
            self.gui.forward_transformation_box.textChanged.disconnect()
            self.gui.forward_transformation_box.textChanged.connect(self.save_transformation)
        self.suppress_change = False
        self.save_transformation()

    def reverse_transformation_box_changed(self):
        if not self.suppress_change:
            self.r_changed = True
            self.logger.debug('Reverse transformation box edited')
            self.gui.reverse_transformation_box.textChanged.disconnect()
            self.gui.reverse_transformation_box.textChanged.connect(self.save_transformation)

        self.suppress_change = False
        self.save_transformation()

    @staticmethod
    def delete_widget_from_container(widget, container):
        container.removeWidget(widget)
        widget.deleteLater()

    def setup_tab(self, button_list=None, lineddit_list=None, listbox=None, item_name=None, new_item=None, updated_item=None, form_objects=None, form_label=None):

        for button in button_list:
            if 'add_button' in button.objectName():
                button.clicked.connect(lambda: self.listbox_add(listbox=listbox,
                                                                item=new_item(),
                                                                form=form_objects,
                                                                item_name=item_name,
                                                                form_label=form_label))
            if 'delete_button' in button.objectName():
                button.clicked.connect(lambda: self.listbox_delete(listbox=listbox,
                                                                   form=form_objects,
                                                                   item_name=item_name,
                                                                   form_label=form_label))

        listbox.clicked.connect(lambda: self.listbox_clicked(listbox=listbox,
                                                             form=form_objects,
                                                             item_name=item_name,
                                                             form_label=form_label))
        for lineddit in lineddit_list:
            lineddit.setEnabled(False)
            lineddit.editingFinished.connect(lambda: self.update_listbox(listbox=listbox,
                                                                         updated_item=updated_item(),
                                                                         item_name=item_name,
                                                                         form_label=form_label))

    def update_tabs(self):
        current_tab_name = self.gui.tabWidget.currentWidget().objectName()
        if current_tab_name == 'tab_robot_params' or current_tab_name == 'tab_opt_params':
            self.update_transformations_tab()
        self.save_transformation()

    def update_transformations_tab(self):
        constant_list = ''
        f_transform_header = 'def forward_transformations('
        r_transform_header = 'def reverse_transformations('

        f_existing_params = []
        r_existing_params = []

        def add_params_to_list(param_text, param_list):  # adds parameters to a list but removes the parameter from param_text if it is not in the parameter data
            lines = param_text.splitlines(keepends=False)
            for line in list(lines):
                param_name = line.split()[0][1:-2]
                if param_name != 'etu':
                    if next((item for item in self.rparams if item['parameter_name'] == param_name), None) is None or next((item for item in self.oparams if item['parameter_name'] == param_name), None) is None:
                        lines.remove(line)
                    else:
                        param_list.append(param_name)
            return '\n'.join(lines) + '\n'

        if not self.f_changed:
            self.f_text = add_params_to_list(self.f_text, f_existing_params)
        if not self.r_changed:
            self.r_text = add_params_to_list(self.r_text, r_existing_params)

        for param in self.rparams + self.oparams:
            name = param['parameter_name']
            if name != 'deleted':
                if param.get('display_name') is None:  # determines if we are in rparam (True) or oparam (False)
                    r_transform_header += name + ', '
                    if (not self.f_changed) and name not in f_existing_params:
                        self.f_text += f'\t"{name}": None,\n'
                else:
                    f_transform_header += name + ', '
                    r_transform_header += name + ', '
                    if (not self.r_changed) and name not in r_existing_params:
                        self.r_text += f'"{name}": None,\n'
                for key, value in param.items():
                    line = ''
                    if key in ['min', 'max'] and param.get('type') == 'robot_parameter':
                        line = f'{name}_{key} = {value} #{param["units"]}#'
                    elif key in ['concentration', 'molar_weight', 'density'] and param.get('type') == 'chemical':
                        val, units = split_value_from_units(value)
                        line = f'{name}_{key} = {val} #{units}#'
                    if line != '':
                        line += '\n'
                        constant_list += line

        f_transform_header += ')'
        r_transform_header += ')'
        self.gui.transformations_flabel.setText(f_transform_header)
        self.gui.transformations_rlabel.setText(r_transform_header)
        self.gui.constant_list.setPlainText(constant_list)

    def listbox_add(self, listbox, item, item_name, form_label, form=None):
        self.logger.debug('adding item to a listbox')
        count = listbox.count()
        if count == 0 and form is not None:
            for form_object in form['lineEdit'] + form['comboBox']:
                eval(f'self.gui.{form_object[0]}.setEnabled(True)')

        new_item = QtWidgets.QListWidgetItem(item[item_name])
        listbox.addItem(new_item)
        listbox.setCurrentItem(new_item)
        new_item.setSelected(True)

        self.listbox_add_data(listbox, new_item=new_item, new_data=item)
        self.update_form(listbox=listbox, item=item, item_name=item_name, form=form, form_label=form_label)

    def listbox_add_data(self, listbox, new_item, new_data):
        if listbox.objectName() == 'rparams_list_widget':
            self.rparams.append(new_data)
            new_item.setData(1, new_data['id'])
            self.current_rparam_id += 1
        elif listbox.objectName() == 'oparams_list_widget':
            self.oparams.append(new_data)
            new_item.setData(1, new_data['id'])
            self.current_oparam_id += 1
        elif listbox.objectName() == 'obparams_list_widget':
            self.obparams.append(new_data)
            new_item.setData(1, new_data['id'])
            self.current_obparam_id += 1

    def listbox_get_data(self, listbox, id):
        if listbox.objectName() == 'rparams_list_widget':
            data_list = self.rparams
        elif listbox.objectName() == 'oparams_list_widget':
            data_list = self.oparams
        elif listbox.objectName() == 'obparams_list_widget':
            data_list = self.obparams

        for data in data_list:
            if data['id'] == id:
                return data

    def listbox_update_data(self, listbox, current_item, updated_data):
        if listbox.objectName() == 'rparams_list_widget':
            data_list = self.rparams
        elif listbox.objectName() == 'oparams_list_widget':
            data_list = self.oparams
        elif listbox.objectName() == 'obparams_list_widget':
            data_list = self.obparams

        id = current_item.data(1)
        for data in data_list:
            if data['id'] == id:
                for key, value in updated_data.items():
                    data[key] = value

    def listbox_delete_data(self, listbox, id):
        true_delete = True
        if listbox.objectName() == 'rparams_list_widget':
            data_list = self.rparams
        elif listbox.objectName() == 'oparams_list_widget':
            data_list = self.oparams
            true_delete = True
        elif listbox.objectName() == 'obparams_list_widget':
            data_list = self.obparams
            true_delete = True

        for data in data_list:
            if data['id'] == id:
                if true_delete:  # should only be called on the last item in the listbox
                    data_list.remove(data)
                    self.current_oparam_id -= 1
                # else:
                #     for key in data.keys():
                #         if key != 'id' and isinstance(data[key], str):
                #             data[key] = 'deleted'

    def update_form(self, listbox, item, item_name,  form_label, form=None, up_date_tabs=True):
        if form is not None:
            listbox.currentItem().setText(item[item_name])
            form_label.setText(item[item_name])
            for form_object in form['lineEdit']:
                eval(f'self.gui.{form_object[0]}.setText(item["{form_object[1]}"])')
            for form_object in form['comboBox']:
                self.update_combobox(form_object_name=form_object, item=item)
        if up_date_tabs:
            self.update_tabs()

    def update_combobox(self, form_object_name, item):
        form_object = eval(f'self.gui.{form_object_name[0]}')
        if form_object.objectName() == 'rparam_stock_tray':
            stock_tray_name = item[form_object_name[1]]
            if self.robot_name == 'Bismuth':
                stock_tray_name = int(stock_tray_name)
            if stock_tray_name not in self.stock_trays:
                self.stock_trays.append(stock_tray_name)
                form_object.addItem(stock_tray_name)
            form_object.setCurrentIndex(self.stock_trays.index(stock_tray_name))
        elif form_object.objectName() == 'rparam_type' or form_object.objectName() == 'obparam_operator':
            form_object.setCurrentIndex(form_object.findText(item[form_object_name[1]]))

    def update_listbox(self, listbox, updated_item, item_name, form_label, update_data=True):

        current_item = listbox.currentItem()
        if current_item is None:
            return

        if update_data:
            self.listbox_update_data(listbox=listbox, current_item=current_item, updated_data=updated_item)
        form_label.setText(updated_item[item_name])
        current_item.setText(updated_item[item_name])
        self.update_tabs()

    def listbox_clicked(self, listbox, item_name, form_label, form=None):
        item = listbox.currentItem()
        current_item = self.listbox_get_data(listbox=listbox, id=item.data(1))
        self.update_form(listbox=listbox, item=current_item, item_name=item_name, form=form, form_label=form_label)

    def listbox_delete(self, listbox, item_name, form_label, form=None):
        if listbox.objectName() == 'oparams_list_widget':
            listbox.setCurrentRow(listbox.count()-1)
        item = listbox.currentItem()
        if item is None:
            return
        row = listbox.currentRow()
        item = listbox.takeItem(row)
        self.listbox_delete_data(listbox, id=item.data(1))
        del item
        item = listbox.currentItem()
        if item is not None:
            self.update_form(listbox=listbox, item=self.listbox_get_data(listbox=listbox, id=item.data(1)), item_name=item_name, form_label=form_label, form=form)
        else:
            for form_object in form['lineEdit'] + form['comboBox']:
                eval(f'self.gui.{form_object[0]}.setEnabled(False)')
            self.update_tabs()

    def choose_experimental_folder(self, override_prompt=False):
        if not override_prompt:
            if show_dialog_box(message='This will overwrite current parameters. Do you wish to continue?', dialog_type='prompt_cont', title='Import configuration') != QtWidgets.QMessageBox.Yes:
                return

        root = tk.Tk()
        root.withdraw()
        initial_dir = os.path.dirname(__file__) if self.experiment_directory == "" else self.experiment_directory
        experimental_folder = filedialog.askdirectory(initialdir=initial_dir, mustexist=True)
        self.experiment_directory = experimental_folder
        self.import_transformation(file_path=os.path.join(self.experiment_directory, 'transformations_config.py'))

    def import_transformation(self, file_path=None):
        if file_path is None or isinstance(file_path, bool):
            error_msg = 'Transformation file is not accessible'
            if show_dialog_box(message='This will overwrite current parameters. Do you wish to continue?', dialog_type='prompt_cont', title='Import configuration') != QtWidgets.QMessageBox.Yes:
                return

            root = tk.Tk()
            root.withdraw()

            file_path = filedialog.askopenfilename()
        else:
            error_msg = 'Transformation file not found, a new one will be created'
        try:
            with open(file_path, 'r') as import_file:
                raw_lines = import_file.readlines()
        except IOError:
            self.logger.debug(error_msg)
            show_dialog_box(message=error_msg, dialog_type='alert', title='File Error')
            return

        lines = [x.strip('\n') for x in raw_lines]
        self.gui.rparams_list_widget.clear()
        self.gui.oparams_list_widget.clear()
        rparam_str = self.extract_parameters_as_string(parameter_header='ROBOT_PARAMS = {', lines=lines)
        self.convert_robot_parameters(rparam_str)

        oparam_str = self.extract_parameters_as_string(parameter_header='OPTIMIZER_PARAMS = {', lines=lines)
        self.convert_optimizer_parameters(oparam_str)

        obparam_str = self.extract_parameters_as_string(parameter_header='OBJECTIVES = {', lines=lines)
        self.convert_objectives(obparam_str)

        self.suppress_change = False
        self.gui.forward_transformation_box.setPlainText(self.extract_code_sections(initial_str='def forward_transformations(', term_str='def reverse_transformations(', lines=raw_lines))
        self.gui.reverse_transformation_box.setPlainText(self.extract_code_sections(initial_str='def reverse_transformations(', term_str='will never be found', lines=raw_lines))
        self.update_transformations_tab()
        self.tab_changed(3)

    @staticmethod
    def extract_parameters_as_string(parameter_header, lines):
        ret_str = ''
        mode = 'search'
        for line in lines:
            if mode == 'search':
                if line == parameter_header:
                    mode = 'extract'
                    line = '{'
            if mode == 'extract':
                ret_str += line.strip('')
                if line == '}':
                    break
        return ret_str

    @staticmethod
    def extract_code_sections(initial_str, term_str, lines):
        ret_str = ""
        mode = 'search'
        for line in lines:
            if term_str in line:
                break
            if mode == 'search':
                if initial_str in line:
                    mode = 'extract'
                    line = ''
            if mode == 'extract':
                if len(line) > 0 and line[0] == '\t':  # remove first tab
                    line = line[1:]
                ret_str += line
        return ret_str

    def convert_robot_parameters(self, rparam_str):
        self.current_rparam_id = 0
        self.rparams = []
        rparams = ast.literal_eval(rparam_str)
        for key, rparam in rparams.items():
            if rparam.get('min') is None:
                rtype = 'chemical'
                conc_value = rparam['concentration']['value']
                conc_units = rparam['concentration']['units']

                MW_value = rparam['molar_weight']['value']
                MW_units = rparam['molar_weight']['units']

                density_value = rparam['density']['value']
                density_units = rparam['density']['units']

            else:
                rtype = 'robot_parameter'
                conc_value = '0'
                conc_units = self.default_units['concentration']

                MW_value = '0'
                MW_units = self.default_units['molar_weight']

                density_value = '0'
                density_units = self.default_units['density']
            if self.robot_name == 'Bismuth':
                stock_name = 'pump_number'
            else:
                stock_name = 'stock_tray_name'
            new_rparam = {
                'id': self.current_rparam_id,
                'type': rtype,
                'parameter_name': key,
                'min': str(rparam.get('min', '')),
                'max': str(rparam.get('max', '')),
                'units': rparam.get('units', ''),
                'stock_tray_name': rparam.get(stock_name, self.stock_trays[0]),
                'index':  str(rparam.get('index', '0')).strip('[]'),
                'concentration': str(conc_value) + ' ' + conc_units,
                'molar_weight': str(MW_value) + ' ' + MW_units,
                'density': str(density_value) + ' ' + density_units
            }
            self.listbox_add(listbox=self.gui.rparams_list_widget, form_label=self.gui.rparam_lable, item=copy(new_rparam), item_name='parameter_name', form=self.rparam_form_objects)

    def convert_optimizer_parameters(self, oparam_str):
        self.current_oparam_id = 0
        self.oparams = []
        oparams = ast.literal_eval(oparam_str)
        for key, oparam in oparams.items():
            new_oparam = {
                'id': self.current_oparam_id,
                'parameter_name': key,
                'display_name': oparam['display_name'],
                'minimum': str(oparam['minimum']),
                'maximum': str(oparam['maximum']),
            }
            self.listbox_add(listbox=self.gui.oparams_list_widget, form_label=self.gui.oparam_lable, item=copy(new_oparam), item_name='parameter_name', form=self.oparam_form_objects)

    def convert_objectives(self, obparam_str):
        self.current_obparam_id = 0
        self.obparams = []
        obparams = ast.literal_eval(obparam_str)
        for key, obparam in obparams.items():
            new_obparam = {
                'id': self.current_obparam_id,
                'parameter_name': key,
                'operator':  obparam.get('operator', self.comparison_operators[0]),
                'bound': str(obparam['bound']),
            }
            self.listbox_add(listbox=self.gui.obparams_list_widget, form_label=self.gui.obparam_lable, item=copy(new_obparam), item_name='parameter_name', form=self.obparam_form_objects)

    def save_transformation(self):
        # root = tk.Tk()
        # root.withdraw()
        # file_path = filedialog.asksaveasfilename()
        # if file_path == '':
        #     logger.debug('file not set')
        #     return
        # if file_path[-3:] != '.py':
        #     file_path = file_path + '.py'
        file_path = os.path.join(self.experiment_directory, 'transformations_config.py')
        with open(file_path, 'w') as export_file:

            # robot parameters
            export_file.write('ROBOT_PARAMS = {\n')
            for rparam in self.rparams:

                export_file.write(f'\t"{rparam["parameter_name"]}": {{\n')
                for key, value in rparam.items():
                    if key in ['index'] and rparam['type'] == 'chemical':
                        export_file.write(f'\t\t"{key}": [{value}],\n')
                    elif key in ['concentration', 'density', 'molar_weight'] and rparam['type'] == 'chemical':
                        val, units = split_value_from_units(value)
                        export_file.write(f'\t\t"{key}": {{"value": {val}, "units": "{units}"}},\n')
                    elif key == 'stock_tray_name' and rparam['type'] == 'chemical':
                        if self.robot_name == 'Bismuth':
                            export_file.write(f'\t\t"pump_number": {value},\n')
                        else:
                            export_file.write(f'\t\t"{key}": "{value}",\n')
                    elif key == "units" and rparam['type'] == 'robot_parameter':
                        export_file.write(f'\t\t"{key}": "{value}",\n')
                    elif key in ['max', 'min'] and rparam['type'] == 'robot_parameter':
                        export_file.write(f'\t\t"{key}": {value},\n')
                export_file.write(f'\t}},\n')
            export_file.write(f'}}\n\n')

            # optimizer parameters
            export_file.write('OPTIMIZER_PARAMS = {\n')
            for oparam in self.oparams:
                export_file.write(f'\t"{oparam["parameter_name"]}": {{\n')
                for key, value in oparam.items():
                    if key == "display_name":
                        export_file.write(f'\t\t"{key}": "{value}",\n')
                    elif key in ['maximum', 'minimum']:
                        export_file.write(f'\t\t"{key}": {value},\n')
                export_file.write(f'\t}},\n')
            export_file.write(f'}}\n\n\n')

            # objectives
            export_file.write('OBJECTIVES = {\n')
            for obparam in self.obparams:
                export_file.write(f'\t"{obparam["parameter_name"]}": {{\n')
                for key, value in obparam.items():
                    if key == 'bound':
                        export_file.write(f'\t\t"{key}": {value},\n')
                    elif key == 'operator':
                        export_file.write(f'\t\t"{key}": "{value}",\n')
                export_file.write(f'\t}},\n')
            export_file.write(f'}}\n\n\n')

            # transforms
            # constants
            constants = self.gui.constant_list.toPlainText().splitlines(keepends=False)
            export_file.write(f'# constants\n')
            for line in constants:
                export_file.write(f'{line}\n')

            # forward transform
            export_file.write(f'\n{self.gui.transformations_flabel.text()}:\n')
            forward = self.gui.forward_transformation_box.toPlainText().splitlines(keepends=False)
            for line in forward:
                export_file.write(f'\t{line}\n')

            # reverse transform
            export_file.write(f'\n{self.gui.transformations_rlabel.text()}:\n')
            reverse = self.gui.reverse_transformation_box.toPlainText().splitlines(keepends=False)
            for line in reverse:
                export_file.write(f'\t{line}\n')


if __name__ == "__main__":
    import sys

    app = QtWidgets.QApplication(sys.argv)
    MainWindow = TransformationGui()
    MainWindow.show()
    sys.exit(app.exec_())

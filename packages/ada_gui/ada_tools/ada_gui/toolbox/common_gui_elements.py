from PyQt5 import QtWidgets
import tkinter as tk
from tkinter import filedialog
import os
import importlib.util


def show_dialog_box(message, title, dialog_type):
    """
    displays a pop-up dialog box that must be dealt with (forces focus)
    :param message:
    :param title:
    :param dialog_type:
    :return:
    """
    if dialog_type == 'alert':  # warning / error message displayed to user
        icon = QtWidgets.QMessageBox.Critical
        buttons = QtWidgets.QMessageBox.Ok
    elif dialog_type == 'prompt_cont':  # yes/no choice to confirm important actions
        icon = QtWidgets.QMessageBox.Warning
        buttons = QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
    else:
        raise Exception('Unknown dialog type')

    msg_box = QtWidgets.QMessageBox()
    msg_box.setIcon(icon)
    msg_box.setText(message)
    msg_box.setWindowTitle(title)
    msg_box.setStandardButtons(buttons)

    retval = msg_box.exec_()

    return retval


def choose_experimental_folder(override_prompt=False, initial_dir=None):
    if not override_prompt:
        if show_dialog_box(message='This will overwrite current parameters. Do you wish to continue?', dialog_type='prompt_cont', title='Import configuration') != QtWidgets.QMessageBox.Yes:
            return None

    root = tk.Tk()
    root.withdraw()

    experimental_folder = filedialog.askdirectory(initialdir=initial_dir, mustexist=True)
    if experimental_folder == '':
        if override_prompt:
            return choose_experimental_folder(override_prompt=override_prompt)
        return None
    return experimental_folder


def load_configuration_file(module_name, repeat=True, default=False, file_path=None, ):
    if file_path is None:
        root = tk.Tk()
        root.withdraw()
        use_dialog = True
        home_path = os.path.join(os.path.split(os.path.realpath(__file__))[0], r'configuration\default')
    else:
        use_dialog = False
        home_path = ""
    successful = False

    while not successful:
        if use_dialog:
            file_path = filedialog.askopenfilename(initialdir=home_path)
        try:
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            config = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(config)
            if default:
                test = config._DEFAULT
            return config
        except AttributeError as e:
            show_dialog_box(message='This is not a default configuration file', dialog_type='alert', title='File Error')
            if not repeat:
                if use_dialog:
                    return None
                else:
                    raise e
        except Exception as e:
            print(e)
            if use_dialog:
                error_msg = 'Configuration file is not accessible'
            else:
                error_msg = 'Configuration file not found. One will be created automatically'
            show_dialog_box(message=error_msg, dialog_type='alert', title='File Error')
            if not repeat:
                if use_dialog or not default:
                    return None
                else:
                    raise e

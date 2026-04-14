import subprocess

if __name__ == '__main__':
    # subprocess.call("pyuic5 -x transformations-01.ui -o transform_config_gui.py")
    # subprocess.call("pyuic5 -x user_config.ui -o user_config_gui.py")
    # subprocess.call("pyuic5 -x bismuth_gui_main.ui -o bismuth_gui_main.py")
    # subprocess.call("pyuic5 -x bismuth_gui_running.ui -o bismuth_gui_running.py")
    subprocess.call("pyuic5 -x bismuth_gui_running_v2.ui -o bismuth_gui_running.py")
    # subprocess.call("pyuic5 -x ada_utilities_gui.ui -o ada_utilities_gui.py")


import os
import time
from datetime import datetime
import keyboard
import sys
import threading
from simple_pid import PID as pid_control
import numpy as np

# TODO: Add in manual duty control
    # Update: manual duty selection added.
# TODO: Add in PID
    # Update: PID supposedly added in.
# TODO: Add in relay control
    # Update: emulated relay control in.




default_flir_camera_config = {"FAKE_CONFIG": "FAKE_VALUE"}


def datetime_to_file_name(datetime_):
    return datetime_.strftime('%Y_%m_%d_%H_%M_%S_%f')[:-3]

class EmulatedArduinoSSR():
    def set_duty_cycle(self, duty):
        print("EmulatedArduinoSSR::set_duty_cycle(), duty={}".format(duty))


class EmulatedVideoPlate():
    """
    Class for the video plate, combines the NIDAQController and the FLIR cameras.
    """
    def __init__(self,
                 file_name=None,
                 save_photo=True,
                 camera_config={},
                 minimum_sample_interval=0,
                 use_pid = True,
                 *args, **kwargs):
        self.minimum_sample_interval = minimum_sample_interval  # seconds
        self.save_photo = save_photo
        if file_name is not None:
            self.file_name = file_name
        else:
            self.file_name = "saved_data/" + datetime_to_file_name(datetime.now()) + "/data.csv"
            print("Using {} as file name.".format(self.file_name))

        print("Initializing Arduino")
        self.ard = EmulatedArduinoSSR()
        self.worker = threading.Thread(target=self.measurement_loop,
                                       args=())

        self.use_pid = use_pid
        self.pid_control = pid_control(1, 0.1, 0.05, setpoint=0, output_limits=(0., 1.))

        self.stop_measurements = False
        self.dir_name = os.path.dirname(self.file_name)
        self._current_measurement = [None, [0, 0], datetime.now()]

        self.duty_cycle = 0

    def capture_image(self, file_name, file_path):
        print("VideoPlate::capture_image(), file_name={}, file_path={}".format(file_name, file_path))

    def measurement_loop(self):
        while True:
            if self.stop_measurements:
                print('Program is closing...')
                break
            else:
                print("VideoPlate::measurement_loop(), taking temperature measurement.")
                # module, data, time_ = self.take_temp_measurement(save=True)
                # self._current_measurement = [module, data, str(time_)]
                time_ = datetime.now()
                time_file_name = datetime_to_file_name(time_)
                if self.save_photo:
                    self.capture_image(time_file_name, self.dir_name)


                self.hot_plate_control()

                time.sleep(self.minimum_sample_interval)

    def hot_plate_control(self):
        if self.use_pid:
            # use PID control to control temperature
            measured_temp = np.average(self._current_measurement[1])
            duty_cycle = self.pid_control(measured_temp)
        else:
            # use manual duty cycle control
            duty_cycle = self.duty_cycle
        print("Duty cycle to set: {}".format(duty_cycle))
        self.ard.set_duty_cycle(duty_cycle)

    def start_thread(self):
        self.worker.start()

    @property
    def current_measurement(self):
        return [None, [0, 0], datetime.now()]

    def stop(self):
        self.stop_measurements = True
        self.worker.join()

    def start(self):
        self.worker.start()

    def set_temp_setpoint(self, setpoint):
        self.pid_control.setpoint = setpoint

    @property
    def temp_setpoint(self):
        return self.pid_control.setpoint

    def set_duty_cycle(self, duty):
        self.duty_cycle = duty


if __name__ == "__main__":

    vp = EmulatedVideoPlate(minimum_sample_interval=2)
    # vp = VideoPlate(save_photo=False) # Use this if photos not needed.
    vp.start() # start the worker thread
    print("Press CTRL+ALT+SHIFT+ENTER to close program.")
    print("Press CTRL+SHIFT+C to change setpoint.")
    print("Press CTRL+SHIFT+F to change to manual duty cycle control.")
    while True:
        if keyboard.is_pressed("ctrl+alt+shift+ENTER"):
            print('Program is closing...')
            vp.stop() # flags stop and waits for worker to finish current task.
            break
        elif keyboard.is_pressed("ctrl+shift+c"):
            print("Changing setpoint.")
            setpoint = input("Please enter a setpoint: ")
            try:
                setpoint = float(setpoint)
            except Exception as e:
                print(e)
                print("Invalid setpoint entered.")
                continue
            print('Switching to PID control. PID air_controller will take over duty cycle.')
            vp.use_pid = True
            vp.set_temp_setpoint(setpoint)
            continue
        elif keyboard.is_pressed("ctrl+shift+f"):
            print("Changing to manual control.")
            duty = input("Please enter a duty cycle (0 to 1): ")
            try:
                duty = float(duty)
            except Exception as e:
                print(e)
                print("Invalid duty cycle entered.")
                continue
            vp.use_pid = False
            vp.set_duty_cycle(duty)
            continue
        else:
            meas = vp.current_measurement
            if meas is not None:
                module, data, _time = meas
                sys.stdout.write("\rTC0:{} TC1:{}".format(data[0], data[1]))
                sys.stdout.flush()

from nidaq_controller import NIDAQController
import os
import time
from datetime import datetime
from ada_tools.flir.flir import Flir
# from packages.flir.ada_tools.flir.flir import Flir
# import keyboard
import sys
import threading
from simple_pid import PID as pid_control
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from arduino_ssr import ArduinoSSR
from north_c9.controller import C9Controller
from PIL import Image, ImageDraw, ImageFont
import cv2

""" Control modes """
MAN="MANUAL"
HOLD="HOLD"
RAMP="RAMP"
COOL="COOL"
BAKE="BAKE"
IDLE="IDLE"

BAKE_RAMP="BAKE_RAMP"
BAKE_HOLD="BAKE_HOLD"
BAKE_FINAL_TEMP="BAKE_FINAL_TEMP"
BAKE_IDLE="BAKE_IDLE"

#feed this the measured surface temp to get an idea of true temp.
CALIBRATION_OFFSET_POLY = np.poly1d([ 4.18522519E-6,
                                      -1.33977538E-3,
                                      1.50966991E-1,
                                      -2.61330053E0])
# CALIBRATION_OFFSET_POLY = np.poly1d([ 3.74923024E-8,
#                                       -1.87338838E-5,
#                                       3.32697238E-3,
#                                       -1.93917836E-1,
#                                       3.11968762E0])

default_flir_camera_config = {
    "FILE_SUFFIX": (),
    "CAMERA_MODEL": "FLIR Blackfly S Mono 12 MP USB3 Vision (Sony IMX226)",
    "CAMERA_SERIALS": {
        "A": "18384179"
    },
    "IMAGING_PROFILE": {"light_field": True,
                        "dark_field": False,
                        "offsets": [(0, 0)]  # [(0, 0), (10, 0), (0, 10), (-10, 0), (0, -10)]
                        },
    "IMAGE_FILE_FORMAT": ".jpg",
    "IMAGE_RESOLUTION": {
        "HEIGHT": 3000,
        "WIDTH": 4000
    },
    "PIXEL_FORMAT": "BayeRG8",
    "GAMMA": {
        "ENABLE": True,
        "GAMMA_LEVEL": 4
    },
    "EXPOSURE": {
        "AUTO": "single",
        # "AUTO": "off",
        # Below are only in effect if "AUTO" is "off"
        "TRIGGER_WIDTH": False,
        # "EXPOSURE_TIME": 220  # ms
        "EXPOSURE_TIME": 500  # ms
    },
    "WHITE_BALANCE": {
        # "AUTO": "continuous",
        "AUTO": "single",
        "BLUE": 1,
        "BLUE_VAL": 1.95,
        "RED": 0,
        "RED_VAL": 1.8
    },
    "GAIN": {
        "AUTO": "continuous",
        "GAIN": 4.63
    },
    "MISC": {
        "DATE_FORMAT": "%Y-%m-%d_%H-%M-%S-%f",
        "COLOR_TRANSFORMATION_ENABLE": False,
    }

}



def ir_v2t(v):
    # Convert voltage to temperature for IR gun measurements
    # Use the equation for trendline here:
    # https://docs.google.com/spreadsheets/d/163I0_Ejla3zaPiUGsOWS-d_tA-_tfMi749LTgN0eR0s/edit#gid=0
    return (v - 0.0203)/1.91E-3 #For Celcius

def datetime_to_file_name(datetime_):
    return datetime_.strftime("%Y_%m_%d_%H_%M_%S_%f")[:-3]


def date_to_file_name(datetime_):
    return datetime_.strftime('%Y_%m_%d')


class VideoPlate(NIDAQController, Flir):
    """
    Class for the video plate, combines the NIDAQController and the FLIR cameras.

    TODO:
        - Set PID setpoint
        - Control method selection
        - Temperature/image data collection
        - ArduinoSSR PWM control
    """
    def __init__(self,
                 file_name=None,
                 save_photo=True,
                 camera_config=None,
                 minimum_sample_interval=0,
                 mode="IDLE",
                 cool_down_target=25,
                 max_data_queue_length=16,
                 name="hotplate",
                 pid_sensor="TC",
                 *args, **kwargs):
        # save original arguments so we can use them on reset.
        self.original_args = {"file_name": file_name,
                             "save_photo": save_photo,
                             "camera_config": camera_config,
                             "minimum_sample_interval": minimum_sample_interval,
                             "mode": mode,
                             "cool_down_target": cool_down_target,
                             "max_data_queue_length": max_data_queue_length,
                             "name": name,
                             "pid_sensor": pid_sensor}

        # self.setup(**self.original_args, *args, **kwargs)
        self.setup(file_name=file_name,
                    save_photo=save_photo,
                    camera_config=camera_config,
                    minimum_sample_interval=minimum_sample_interval,
                    mode=mode,
                    cool_down_target=cool_down_target,
                    max_data_queue_length=max_data_queue_length,
                    name=name,
                    pid_sensor=pid_sensor,
                    *args, **kwargs)
        self.setup_connections(*args, **kwargs)
        self.write_file_header()

    def setup(self,
             file_name=None,
             save_photo=True,
             camera_config=None,
             minimum_sample_interval=0,
             mode="IDLE",
             cool_down_target=25,
             max_data_queue_length=3,
             name="hotplate",
             pid_sensor="TC",
             *args, **kwargs):
        self.ping_count = 0
        self._worker = None
        self.annotated_image = None
        # self.camera_config = camera_config
        self.camera_config = default_flir_camera_config
        self.name = name
        self.minimum_sample_interval = minimum_sample_interval  # seconds
        self.save_photo = save_photo
        self.mode = mode
        self.bake_mode = BAKE_IDLE
        self.duty_cycle = 0
        self._current_measurement = [None, [0, 0, 0, 0], datetime.now()]
        self._stop_measurement = False
        self._recent_image_path = None
        self.applied_duty_cycle = 0
        self.data_queue = []
        self.max_data_queue_length = max_data_queue_length

        self.bake_hold_time = 0
        self.bake_ramp_rate = 0
        self.bake_temp = 0
        self.bake_final_temp = 40

        self.ramp_rate = 0
        self.ramp_timeout = 100
        self.ramp_start_time = None

        self.hold_start_time = None
        self.hold_time = 0

        self.air_blade_status = True
        self.cool_threshold = 0
        self.approach_threshold = 5

        self.cool_down_start_time = None
        self.cool_down_timeout = 100
        self.cool_down_target = cool_down_target

        self.pid_sensor = pid_sensor

        # Initialise save file
        if file_name is not None:
            self.file_name = file_name # Should be a .csv!
        else:
            now = datetime.now()
            self.file_name = "D:/video_plate/" + date_to_file_name(now) + "/" + datetime_to_file_name(now) + "/data.csv"
        print("Using {} as file name.".format(self.file_name))
        self.dir_name = os.path.dirname(self.file_name)
        self.f = None
        if not os.path.exists(os.path.dirname(self.file_name)):
            os.makedirs(os.path.dirname(self.file_name), exist_ok=True)
        self.f = open(self.file_name, "w+")

        self.dir_name_annotated = os.path.join(self.dir_name, 'annotated')
        if not os.path.exists(self.dir_name_annotated):
            os.makedirs(self.dir_name_annotated, exist_ok=True)

        # Initialise PID control.
        self.temp_pid = pid_control(0.08, 0.00005, 0.3, setpoint=0, output_limits=(-0.2, 1.))
        self.ramp_pid = pid_control(1, 0.0001, 0.01, setpoint=0, output_limits=(-0.2, 1.))

        # create worker thread if it doesn't exist.
        if self._worker is None:
            self._worker = threading.Thread(target=self.worker_loop,
                                            args=(),
                                            daemon=True)

    def take_temp_measurement(self):
        """
        Take a temperature measurement with NIDAQ and IR gun.

        """
        module, data, _time = NIDAQController.take_temp_measurement(self)
        # _t = time.time()
        # ir_voltage = self.ard.read_ir()
        # print(time.time() - _t)
        # ir_temp = ir_v2t(ir_voltage)
        # data.append(ir_temp)
        return module, data, _time

    def write_file_header(self):
        # write header entry into file.
        meas = self.take_temp_measurement()
        self.start_time = None
        save_str = "time," + "sec_from_start," + ",".join(["temp{}".format(i) for i in range(len(meas[1]))])
        save_str += ",temp0_corrected"
        save_str += "\n"
        self.f.write(save_str)


    def setup_connections(self, *args, **kwargs):
        """
        For things that require connections. Don't terminate the connections, just use them as is.
        """
        # Initialise ArduinoSSR
        serial_port = "COM24"
        self.ard = ArduinoSSR(serial_port=serial_port)

        # Initialise NIDAQ
        NIDAQController.__init__(self, *args, **kwargs)

        # C9Controller
        # self.air_controller = C9Controller(address=1, device_serial='FT0MYDQU', use_joystick=False)  # spin coater sn
        self.air_controller = C9Controller(device_serial='FT2UPDM8', use_joystick=False, verbose=True)
        self.air_blade_output = 3
        self.air_blade_off()

        # Initialise FLIR
        if self.camera_config is None:
            print("Using default camera config.")
            self.camera_config = default_flir_camera_config
        Flir.__init__(self, camera_name="A", config=self.camera_config, emulate=False)

    def save_data(self, data, time_):
        """
        Save data to csv file.
        Saved data includes:
            datetime timestamp
            time since start (seconds)
            tempertures of thermocouples.
        """
        datetime_str = time_.strftime('%Y_%m_%d_%H_%M_%S_%f')[:-3] + ","

        if self.start_time is None:
            self.start_time = time.time()
            time_since_start_str = str(0) + ","
        else:
            time_since_start_str = str(time.time() - self.start_time) + ","

        temp_str = ",".join([str(temp) for temp in data])
        temp_str = temp_str + "," + str(self.surface_temp_mapped)
        self.f.write(datetime_str + time_since_start_str + temp_str + "\n")
        self.f.flush()

    def air_blade_on(self):
        if not self.air_blade_status:
            self.air_blade_status = True
            self.air_controller.output(output=self.air_blade_output, state=True)

    def air_blade_off(self):
        if self.air_blade_status:
            self.air_blade_status = False
        self.air_controller.output(output=self.air_blade_output, state=False)

    def start(self):
        """
        Starts the worker thread, and also begins the main loop.
        """
        self.start_worker()

    def stop(self):
        """
        Stops the program.
        _stop_measurement flag makes the worker thread stop.
        """
        self.set_duty_cycle(0)
        self.air_blade_off()
        self._stop_measurement = True
        self._worker.join()
        self.f.close()

    def capture_image(self, file_name, file_path):
        """
        Capture an image, and save its filepath.
        """
        # self.single_capture(file_name=file_name, file_path=file_path)
        image_result = self.acquire_image(return_nd_array=True)
        # image_result = image_result[200:2700, 1500:3300]
        image_result = image_result[200:1500, 2000:3000]
        self.cam.EndAcquisition()
        # save_file_path = os.path.join(file_path, file_name + self.camera_config["IMAGE_FILE_FORMAT"])
        rgb_image = cv2.cvtColor(image_result, cv2.COLOR_BAYER_RG2RGB)
        # cv2.imwrite(save_file_path, rgb_image)

        # old_image_path =  str(os.path.join(file_path, file_name)) + ".jpg"
        new_image_path = str(os.path.join(file_path, 'annotated', file_name)) + ".jpg"
        self.annotate_image(rgb_image, new_image_path)
        self._recent_image_path = new_image_path

    def annotate_image(self, old_image, save_path):
        font_scale = 2.5
        color = (255, 255, 255)
        thickness = 5

        message = f'{self.pid_sensor} Temp: {self.pid_temp:.2f} deg C'
        loc = (0, 100)
        cv2.putText(old_image, message, loc, cv2.FONT_HERSHEY_DUPLEX, font_scale, color, thickness)
        message = f'{self.current_measurement[2].strftime("%Y-%m-%d | %H:%M:%S")}'
        loc = (0, 200)
        cv2.putText(old_image, message, loc, cv2.FONT_HERSHEY_DUPLEX, font_scale, color, thickness)

        cv2.imwrite(save_path, old_image)
        self.annotated_image = old_image

    # def annotate_image(self, old_image_path, new_image_path):
    #     image = Image.open(old_image_path)
    #     draw = ImageDraw.Draw(image)
    #     font = ImageFont.truetype('arial.ttf', size=150)
    #
    #     (x, y) = (50, 50)
    #     # message = f'Temp: {np.average(self.current_measurement[1][:2]):.2f} °C          {self.current_measurement[2].strftime("%Y-%m-%d | %H:%M:%S")}'
    #     message = f'{self.pid_sensor} Temp: {self.pid_temp:.2f} °C          {self.current_measurement[2].strftime("%Y-%m-%d | %H:%M:%S")}'
    #     color = 'rgb(255, 255, 255)'
    #     draw.text((x, y), message, fill=color, font=font)
    #     image.save(new_image_path)

    def worker_loop(self):
        """
        Loop to be traversed by worker thread.
        Updates temperature measurements, takes images.
        Also calls control_select(), which controls logic based on selected mode.
        """
        while True:
            if self._stop_measurement:
                break
            else:
                # Handshake with arduino here?
                if self.ping_count == 20:
                    self.ping_count = 0
                    self.ard.ping()
                else:
                    self.ping_count += 1
                module, data, time_ = self.take_temp_measurement()
                self._current_measurement = [module, data, time_]
                self.add_to_queue(self._current_measurement)
                self.save_data(data, time_)
                time_file_name = datetime_to_file_name(time_)
                if self.save_photo:
                    self.capture_image(time_file_name, self.dir_name)
                self.control_select()
                time.sleep(self.minimum_sample_interval)

    def add_to_queue(self, meas):
        """
        Add the latest temperature data to the data queue so that heating rates can be calculated.
        """
        _, data, time_ = meas
        data_set = {"data": data, "time": time_}
        self.data_queue.append(data_set)
        if len(self.data_queue) > self.max_data_queue_length:
            self.data_queue.pop(0)

    # def cool(self):
    #     self.mode = COOL
    #     self.cool_time_start = time.time()

    def set_duty_cycle(self, duty):
        self.applied_duty_cycle = duty
        self.ard.set_duty_cycle(max(duty, 0))
        if duty < -0.05:
            self.air_blade_on()
        else:
            self.air_blade_off()

    def start_worker(self):
        self._worker.start()

    def control_select(self):
        """
        Use the control style based recent selection.
        ArduinoSSR duty cycle setting is delegated to the _*_loops.
        """
        if self.mode == BAKE:
            self._bake_loop()  # bake_loop takes care of duty cycle
        elif self.mode == HOLD:
            self._hold_loop()
        elif self.mode == RAMP:
            self._ramp_loop()
        elif self.mode == MAN:
            self._manual_loop()
        elif self.mode == IDLE:
            self._idle_loop()
        elif self.mode == COOL:
            self._cool_loop()

    def _cool_loop(self):
        """
        Turn off heater, turn on air blade while still hot.
        Return to idle once target temperature is reached.
        """
        self.set_duty_cycle(-0.2)
        meas_temp = self.pid_temp
        _et = time.time() - self.cool_down_start_time
        if _et < self.cool_down_timeout and meas_temp > self.cool_down_target:
            # self.air_blade_on()
            pass
        else:
            self.air_blade_off()
            self.mode = IDLE

    def _idle_loop(self):
        """
        Idle mode, turn off heater and turn off air blade.
        """
        self.set_duty_cycle(0)
        self.air_blade_off()

    def _manual_loop(self):
        """
        Directly control duty cycle.
        """
        # use manual duty cycle control
        self.set_duty_cycle(self.duty_cycle)

    def _ramp_loop(self):
        """
        Use PID loop to control ramp, rather than temperature.
        Will utilize air blade for negative ramp rates.
        """
        _et = time.time() - self.ramp_start_time
        if _et > self.ramp_timeout:
            self.mode = IDLE
            return
        # use PID control to control ramp
        duty_cycle = self.ramp_pid(self.heating_rate)
        ramp_rate = self.ramp_pid.setpoint
        self.set_duty_cycle(duty_cycle)
        # if ramp_rate < 0:
        #     self.air_blade_on()
        # else:
        #     self.air_blade_off()

    def _hold_loop(self):
        """
        PID control to maintain a temperature setpoint.
        Will use the air blade if the temperature is above the setpoint.
        """
        # if hold time elapsed, return to idle mode.
        _et = time.time() - self.hold_start_time
        if _et > self.hold_time:
            self.mode = IDLE
            self.air_blade_off()
            return
        # use PID control to control temperature
        measured_temp = self.pid_temp
        duty_cycle = self.temp_pid(measured_temp)
        self.set_duty_cycle(duty_cycle)
        # if measured_temp > self.temp_pid.setpoint + self.cool_threshold:
        #     self.air_blade_on()
        # else:
        #     self.air_blade_off()

    def _bake_loop(self):
        """
        A sequence of ramps, holds, and one final hold.
        """
        # if still in BAKE_IDLE mode, need to get bake values
        if self.bake_mode == BAKE_IDLE:
            self.bake_init()
        # First step, ramp until we reach temperature.
        measured_temp = self.pid_temp
        if self.bake_mode == BAKE_RAMP:
            if measured_temp > self.bake_temp + self.cool_threshold:
                self.set_duty_cycle(0)
                # self.air_blade_on()
                # duty_cycle = 0
            else:
                duty_cycle = self.ramp_pid(self.heating_rate)
                self.set_duty_cycle(duty_cycle)
                # self.air_blade_off()
            # Once we approach the temperature, switch over to the other PID and set the time.
            if abs(measured_temp - self.bake_temp) < self.approach_threshold:
                print("\nSwitch over to hold")
                self.bake_mode = BAKE_HOLD
                self.bake_time_start = datetime.now()
            return
        # Now, hold the temperature for the hold time.
        elif self.bake_mode == BAKE_HOLD:
            duty_cycle = self.temp_pid(measured_temp)
            self.set_duty_cycle(duty_cycle)
            # if measured_temp > self.temp_pid.setpoint + self.cool_threshold:
            #     self.air_blade_on()
            # else:
            #     self.air_blade_off()
            # If we've been holding for longer than the hold time, switch back to manual.
            if (datetime.now() - self.bake_time_start).total_seconds() > self.bake_hold_time:
                if len(self.bake_temps) > 0:
                    self.bake_init()
                else:
                    print("\nFinished all bakes, switch over to HOLD mode with setpoint at {}".format(self.bake_final_temp))
                    self.temp_pid.setpoint = self.bake_final_temp  # update the setpoint
                    self.bake_mode = BAKE_FINAL_TEMP
                    self.hold_time = 1000
                    self.hold_start_time = time.time()
                    self.mode = HOLD
        # self.set_duty_cycle(duty_cycle)

    def bake_init(self):
        """
        Sets the next bake variables.
        Should be called once before starting bake, and then whenever switching to another bake cycle.
        """
        self.bake_mode = BAKE_RAMP
        self.bake_hold_time = self.bake_hold_times.pop(0)
        self.bake_ramp_rate = self.bake_ramp_rates.pop(0)
        self.bake_temp = self.bake_temps.pop(0)
        self.ramp_pid.setpoint = self.bake_ramp_rate
        self.temp_pid.setpoint = self.bake_temp

    def set_setpoint(self, target="HOLD", setpoint=None):
        """
        Setting a setpoint for a particular PID controller.
        """
        if setpoint is None:
            raise ValueError("In set_setpoint(): setpoint = {}".format(setpoint))
        if target == HOLD:
            self.temp_pid.setpoint = setpoint
        elif target == RAMP:
            self.ramp_pid.setpoint = setpoint

    def reset(self):
        """
        This method should reset all variables to do with logic and data collection.
        Does not have to disconnect and reconnect, continuing to use reserved resources is OK.
        NEEDS TESTING.
        """
        self._stop_measurement = True
        self._worker.join()
        # self._worker = None
        self.f.close()
        self.setup(**self.original_args)
        # self.setup_connections()
        self.write_file_header()
        self._worker.start()
        # pass

    # Properties
    @property
    def surface_temp(self):
        return self.current_measurement[1][0]

    @property
    def surface_temp_mapped(self):
        return self.surface_temp + CALIBRATION_OFFSET_POLY(self.surface_temp)

    @property
    def current_measurement(self):
        return self._current_measurement

    @property
    def temp_setpoint(self):
        return self.temp_pid.setpoint

    @property
    def average_internal_temp(self):
        return np.average(self.current_measurement[1][:2])

    @property
    def ir_temp(self):
        return 0
        # return self.current_measurement[1][3]

    @property
    def heating_rate(self):
        if len(self.data_queue) >= 2:
            old_data = self.data_queue[0]
            new_data = self.data_queue[-1]
            if self.pid_sensor == "TC":
                new_temp = np.average(new_data["data"][:2])
                old_temp = np.average(old_data["data"][:2])
            elif self.pid_sensor == "TC0":
                new_temp = new_data["data"][0]
                old_temp = old_data["data"][0]
            elif self.pid_sensor == "TC1":
                new_temp = new_data["data"][1]
                old_temp = old_data["data"][1]
            elif self.pid_sensor == "TC2":
                new_temp = new_data["data"][2]
                old_temp = old_data["data"][2]
            elif self.pid_sensor == "IR":
                new_temp = new_data["data"][3]
                old_temp = old_data["data"][3]

                # return (np.average(new_data["data"][:2]) - np.average(old_data["data"][:2])) / (new_data["time"] - old_data["time"]).total_seconds()
            # return (new_data["data"][3] - old_data["data"][3]) / (new_data["time"] - old_data["time"]).total_seconds() #IR gun temps
            return (new_temp - old_temp) / (new_data["time"] - old_data["time"]).total_seconds()
        else:
            return 0.0

    @property
    def pid_temp(self):
        if self.pid_sensor == "TC":
            return self.average_internal_temp
        elif self.pid_sensor == "TC0":
            return self.current_measurement[1][0]
        elif self.pid_sensor == "TC1":
            return self.current_measurement[1][1]
        elif self.pid_sensor == "TC2":
            return self.current_measurement[1][2]
        elif self.pid_sensor == "IR":
            return self.ir_temp
    @property
    def control_mode(self):
        return self.mode


if __name__ == "__main__":

    vp = VideoPlate()
    # vp = VideoPlate(save_photo=False) # Use this if photos not needed.
    vp.start()

    # pid = pid_control(1, 0, 0, setpoint=170, output_limits=(0., 1.))
    # print(pid(169.5))

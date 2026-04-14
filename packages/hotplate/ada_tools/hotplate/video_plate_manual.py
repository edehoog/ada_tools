from video_plate_core import VideoPlate, MAN, HOLD, RAMP, COOL, BAKE, IDLE, BAKE_RAMP, BAKE_HOLD, BAKE_FINAL_TEMP
import keyboard
import numpy as np
import time
import sys
import matplotlib.pyplot as plt
import cv2
import matplotlib.image as mpimg


class VideoPlateManual(VideoPlate):
    def __init__(self,
                 file_name=None,  # accounted for
                 save_photo=True,  # accounted for
                 camera_config=None,  # accounted for
                 minimum_sample_interval=0,  # accounted for
                 mode="IDLE",
                 cool_down_target=25,
                 max_data_queue_length=3,
                 name="hotplate",
                 pid_sensor="TC",
                 *args, **kwargs):
        VideoPlate.__init__(self,
                            file_name=file_name,  # accounted for
                            save_photo=save_photo,  # accounted for
                            camera_config=camera_config,  # accounted for
                            minimum_sample_interval=minimum_sample_interval,  # accounted for
                            mode=mode,
                            cool_down_target=cool_down_target,
                            max_data_queue_length=max_data_queue_length,
                            name=name,
                            pid_sensor=pid_sensor,
                            *args, **kwargs)

        self.im_container = None
        self.ax = None

    def print_options(self):
        print("Press CTRL+ALT+SHIFT+ENTER to close program.")
        print("Press CTRL+ALT+1 to change setpoint.")
        print("Press CTRL+ALT+2 to change to manual duty cycle control.")
        print("Press CTRL+ALT+3 to change ramp setpoint.")
        print("Press CTRL+ALT+4 to set bake values.")
        print("Press CTRL+ALT+5 to cool.")
        print("Press CTRL+ALT+6 to reset.")
        print("Press CTRL+ALT+7 to change PID temperature sensors.")
        print("Press CTRL+ALT+8 to show these options again.")

    def listen_and_update(self):
        """
        Listen for key combinations, and update status if nothing heard.
        """
        while True:
            if keyboard.is_pressed("ctrl+alt+shift+ENTER"):
                print("\nProgram is closing...")
                self.stop()  # flags stop and waits for worker to finish current task.
                plt.close()
                break
            elif keyboard.is_pressed("ctrl+alt+1"):
                self.hold()
                continue
            elif keyboard.is_pressed("ctrl+alt+2"):
                self.manual_control()
                continue
            elif keyboard.is_pressed("ctrl+alt+3"):
                self.ramp()
                continue
            elif keyboard.is_pressed("ctrl+alt+4"):
                self.bake()
                continue
            elif keyboard.is_pressed("ctrl+alt+5"):
                print("\nBegin cooling.")
                self.cool_prompt()
                continue
            elif keyboard.is_pressed("ctrl+alt+6"):
                self.reset_prompt()
                continue
            elif keyboard.is_pressed("ctrl+alt+7"):
                self.sensor_prompt()
                continue
            elif keyboard.is_pressed("ctrl+alt+8"):
                self.print_options()
                continue
            else:
                self.update_status()
                continue

    def update_status(self):
        """
        Shows the most recent thermocouple measurement on the console.
        Also opens the most recent image saved, if it exists.
        """
        meas = self.current_measurement
        if meas is not None:
            module, data, _time = meas
            heating_rate = self.heating_rate

            if self.mode == HOLD:
                value = f'{self.temp_pid.setpoint} °C'
            elif self.mode == RAMP:
                value = f'{self.ramp_pid.setpoint} °C/s'
            else:
                value = ''

            # output_str = f"\rTC0:{data[0]:.2f} °C \tTC1:{data[1]:.2f} °C \tHeating_rate:{heating_rate:.2f} °C/s \tDuty:{self.applied_duty_cycle:.2f} \tAirblade status: {self.air_blade_status} \tMode: {self.mode}({value})    "
            # output_str = f"\rTC0:{data[0]:.2f} °C \tTC1:{data[1]:.2f} °C \tTC2:{data[2]:.2f} °C \tTCavg:{self.average_internal_temp:.2f} °C \tIR: {self.ir_temp:.2f}°C \tdT/dt:{heating_rate:.2f} °C/s \tDuty:{self.applied_duty_cycle:.2f} \tAirblade: {self.air_blade_status} \tMode: {self.mode}({value}) \t Sensor: {self.pid_sensor}    "
            output_str = f"\rTC0:{data[0]:.2f} °C \tTC1:{data[1]:.2f} °C \tTC2:{data[2]:.2f} °C \tTC0(mapped){self.surface_temp_mapped:.2f}°C \tdT/dt:{heating_rate:.2f} °C/s \tDuty:{self.applied_duty_cycle:.2f} \tAirblade: {self.air_blade_status} \tMode: {self.mode}({value}) \t Sensor: {self.pid_sensor}    "
            if self.mode == BAKE:
                value = 'NA'
                if self.bake_mode == BAKE_RAMP:
                    value = f'{self.bake_ramp_rate:.2f} °C/s to {self.bake_temp} °C'
                elif self.bake_mode == BAKE_HOLD:
                    value = f'{self.bake_temp:.2f} °C'
                elif self.bake_mode == BAKE_FINAL_TEMP:
                    value = f'{self.bake_final_temp:.2f} °C'
                else:
                    value = 'NA'

                output_str += f'\tBake Mode: {self.bake_mode}({value})'
            sys.stdout.write(output_str)
            sys.stdout.flush()

        if self.annotated_image is not None and self.save_photo:
            image = cv2.cvtColor(self.annotated_image, cv2.COLOR_BGR2RGB)
            if self.im_container is None:
                self.ax = plt.subplot(1, 1, 1)
                self.im_container = self.ax.imshow(image)
            else:
                try:  # in case the annotated image is in process of saving
                    self.im_container.set_data(image)
                    plt.pause(0.01)
                except:
                    pass

    def sensor_prompt(self):
        """
        Change temperature sensor.
        """
        while True:
            sensor = input("\nEnter TC or IR for sensor switch: ")
            sensor = sensor.strip()
            if sensor == "TC":
                self.pid_sensor = "TC"
                print("Using thermocouples for PID.")
            elif sensor == "TC0":
                self.pid_sensor = "TC0"
                print("Using thermocouple 0 for PID.")
            elif sensor == "TC1":
                self.pid_sensor = "TC1"
                print("Using thermocouple 1 for PID.")
            elif sensor == "TC2":
                self.pid_sensor = "TC2"
                print("Using thermocouple 2 for PID.")
            elif sensor == "IR":
                self.pid_sensor = "IR"
                print("Using infrared for PID.")
            else:
                print("Change cancelled.")
            break

    def reset_prompt(self):
        """
        Cool down to given temp.
        """
        print("\nReset triggered.")
        while True:
            reset = input("\nEnter Y or y to confirm.")
            reset = reset.strip()
            if reset == "y" or reset == "Y":
                print("Resetting...")
                self.im_container = None
                self.ax = None
                plt.clf()
                self.reset()
            else:
                print("Reset cancelled.")
            break

    def manual_control(self):
        """
        Manual duty cycle control. Disables PID control.
        """
        print("\nChanging to manual control.")
        while True:
            duty = input("\nPlease enter a duty cycle (0 to 1): ")
            try:
                duty = float(duty)
            except Exception as e:
                print(e)
                print("Invalid duty cycle entered.")
                continue
            break
        self.mode = MAN
        # self._use_pid = False
        self.duty_cycle = duty



    def bake(self):
        """
        Get values for baking. Need to get ramp rates, baking temperatures, hold times, final temeprature.
        """
        print("\nChanging to bake control.")
        while True:
            while True:
                ramp_rate = input("\nPlease enter one or more ramp rates, separated by space: ")
                try:
                    ramp_rate = ramp_rate.split(" ")
                    self.bake_ramp_rates = list(map(float, ramp_rate))
                    # ramp_rate = float(ramp_rate)
                except Exception as e:
                    print(e)
                    print("Invalid value entered.")
                    continue
                break
            while True:
                temp = input("\nPlease enter a temperature: ")
                try:
                    temp = temp.split(" ")
                    self.bake_temps = list(map(float, temp))
                    # temp = float(temp)
                except Exception as e:
                    print(e)
                    print("Invalid value entered.")
                    continue
                break
            while True:
                hold_time = input("\nPlease enter a hold time: ")
                try:
                    hold_time = hold_time.split(" ")
                    self.bake_hold_times = list(map(float, hold_time))
                    # hold_time = float(hold_time)
                except Exception as e:
                    print(e)
                    print("Invalid value entered.")
                    continue
                break
            while True:
                bake_temp = input("\nPlease enter a final bake temperature: ")
                try:
                    self.bake_final_temp = float(bake_temp)
                except Exception as e:
                    print("Invalid value entered, using {}C as final bake temperature.".format(self.bake_final_temp))
                break
            if len(self.bake_temps) == len(self.bake_ramp_rates) == len(self.bake_hold_times):
                break
            else:
                print("Value sets not of same length")
        self.mode = BAKE

    def ramp(self):
        """
        Use PID control for ramp rate.
        """
        print("\nChanging to ramp control.")
        while True:
            setpoint = input("\nPlease enter a setpoint: ")
            try:
                setpoint = float(setpoint)
            except Exception as e:
                print(e)
                print("Invalid setpoint entered.")
                continue
            break
        while True:
            timeout = input("\nPlease enter a timeout in seconds: ")
            try:
                timeout = float(timeout)
            except Exception as e:
                print(e)
                print("Invalid time entered.")
                continue
            break
        print("Switching to ramp mode. Ramp PID will take over duty cycle")
        self.mode = RAMP
        self.set_setpoint(target=RAMP, setpoint=setpoint)
        self.ramp_start_time = time.time()
        self.ramp_timeout = timeout

    def cool_prompt(self):
        """
        Cool down to given temp.
        """
        print("\nChanging to cool mode.")
        while True:
            temp = input("\nPlease enter a temperature to cool to: ")
            try:
                temp = float(temp)
            except Exception as e:
                print(e)
                print("Invalid temperature entered.")
                continue
            break
        while True:
            timeout = input("\nPlease enter a timeout in seconds: ")
            try:
                timeout = float(timeout)
            except Exception as e:
                print(e)
                print("Invalid time entered.")
                continue
            break
        print("Switching to cooling mode.")
        self.cool_down_timeout = timeout
        self.cool_down_target = temp
        self.cool_down_start_time = time.time()
        self.mode = COOL

    def hold(self):
        """
        Enables PID control and updates the setpoint.
        """
        print("\nChanging setpoint.")
        while True:
            setpoint = input("\nPlease enter a setpoint: ")
            try:
                setpoint = float(setpoint)
            except Exception as e:
                print(e)
                print("Invalid setpoint entered.")
                continue
            break
        while True:
            timeout = input("\nPlease enter a time in seconds: ")
            try:
                timeout = float(timeout)
            except Exception as e:
                print(e)
                print("Invalid time entered.")
                continue
            break
        print("Switching to PID control. PID controller will take over duty cycle.")
        self.set_setpoint(target=HOLD, setpoint=setpoint)
        self.hold_time = timeout
        self.hold_start_time = time.time()
        self.mode = HOLD

    def start(self):
        VideoPlate.start(self)
        self.print_options()
        self.listen_and_update()


if __name__ == "__main__":

    vp = VideoPlateManual(pid_sensor="TC0")
    # vp = VideoPlateManual(pid_sensor="TC0", save_photo=False) # Use this if photos not needed.
    vp.start()

from video_plate_core import VideoPlate, MAN, HOLD, RAMP, COOL, BAKE, IDLE, BAKE_RAMP, BAKE_HOLD, BAKE_FINAL_TEMP, BAKE_IDLE
import numpy as np
import sys
import time
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

class VideoPlateRobo(VideoPlate):
    def __init__(self,
                 file_name=None,  # accounted for
                 save_photo=True,  # accounted for
                 camera_config=None,  # accounted for
                 minimum_sample_interval=0,  # accounted for
                 mode="IDLE",
                 cool_down_target=25,
                 max_data_queue_length=3,
                 name="hotplate",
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
                            *args, **kwargs)

    def cool(self, target_temp=40, timeout=1000):
        self.cool_down_target = target_temp
        self.cool_down_timeout = timeout
        self.cool_down_start_time = time.time()
        self.mode = COOL

    def hold(self, target_temp=40, hold_time=100):
        self.hold_start_time = time.time()
        self.set_setpoint(target=HOLD, setpoint=target_temp)
        self.hold_time = hold_time
        self.mode = HOLD

    def ramp(self, target_temp=40, ramp_rate=0.1, ramp_timeout=100):
        self.ramp_start_time = time.time()
        self.set_setpoint(target=RAMP, setpoint=ramp_rate)
        self.ramp_timeout = ramp_timeout
        self.mode = RAMP

    def bake(self, target_temp=40, ramp_rate=0.1, hold_time=100, cool_temp=40):
        if isinstance(target_temp, list):
            temps = target_temp
            assert len(temps) == len(ramp_rate) == len(hold_time), f'must provide ramp_rate and hold_time for each temperature'
            ramps = ramp_rate
            holds = hold_time
        else:
            temps = [target_temp]
            ramps = [ramp_rate]
            holds = [hold_time]
        self.bake_temps = temps
        self.bake_hold_times = holds
        self.bake_ramp_rates = ramps
        self.bake_final_temp = cool_temp
        self.BAKE_MODE = BAKE_IDLE
        self.mode = BAKE

    def start(self):
        VideoPlate.start(self)
        self.mode = IDLE
        self.bake_mode = BAKE_IDLE

    def process_sample(self, sample):
        current_task = next(sample["data"]["tasks"])
        if current_task["task_name"] != self.name:
            raise ValueError("Task {} not meant for {}".format(current_task["task_name"], self.name))
        # Parse task_data and trigget corresponding operation.
        d = current_task["task_data"]
        op = d["operation"]
        if op == "cool":
            target_temp = d["temp"]
            timeout = d["timeout"]
            self.cool(target_temp=target_temp, timeout=timeout)
        elif op == "hold":
            target_temp = d["temp"]
            hold_time = d["timeout"]
            self.hold(target_temp=temp, hold_time=hold_tme)
        elif op == "ramp":
            target_temp = d["temp"]
            ramp_rate = d["ramp_rate"]
            timeout = d["timeout"]
            self.ramp(target_temp=target_temp, ramp_rate=ramp_rate, ramp_timeout=ramp_timeout)
        elif op == "bake":
            target_temp = d["temp"]
            ramp_rate = d["ramp_rate"]
            hold_time = d["timeout"]
            cool_temp = d["cool_temp"]
            self.bake(target_temp=target_temp, ramp_rate=ramp_rate, hold_time=hold_time, cool_temp=cool_temp)

if __name__ == "__main__":
    vp = VideoPlateRobo()
    vp.start()
    vp.hold(target_temp=50, hold_time=20)


    while(vp.control_mode == HOLD):
        module, data, _time = vp.current_measurement
        heating_rate = vp.heating_rate

        if vp.mode == HOLD:
            value = f'{vp.temp_pid.setpoint} °C'
        elif vp.mode == RAMP:
            value = f'{vp.ramp_pid.setpoint} °C/s'
        else:
            value = ''



        output_str = f"\rTC0:{data[0]:.2f} °C \tTC1:{data[1]:.2f} °C \tHeating_rate:{heating_rate:.2f} °C/s \tDuty:{vp.applied_duty_cycle:.2f} \tAirblade status: {vp.air_blade_status} \tMode: {vp.mode}({value})    "
        if vp.mode == BAKE:
            value = 'NA'
            if vp.bake_mode == BAKE_RAMP:
                value = f'{vp.bake_ramp_rate:.2f} °C/s to {vp.bake_temp} °C'
            elif vp.bake_mode == BAKE_HOLD:
                value = f'{vp.bake_temp:.2f} °C'
            elif vp.bake_mode == BAKE_FINAL_TEMP:
                value = f'{vp.bake_final_temp:.2f} °C'
            else:
                value = 'NA'

            output_str += f'\tBake Mode: {vp.bake_mode}({value})'

        sys.stdout.write(output_str)
        sys.stdout.flush()

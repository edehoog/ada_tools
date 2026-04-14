import nidaqmx
from nidaqmx import Task
from datetime import datetime
from nidaqmx.constants import Edge
from nidaqmx.constants import AcquisitionType
import time
import os

class NIDAQController():
    def __init__(self, filename=None):
        """
        Constructor for the NIDAQController.
        Will create separate tasks for each measurement type (thermal, electric current, etc.).
        Measurements will also be saved to their own individual data save slots.
        """
        self.tasks = {}
        #Initialise the NIDAQ system
        self.system = nidaqmx.system.System.local()
        print("{} devices detected.".format(len(self.system.devices)))
        print("NIDAQ modules detected: {}".format(self.system.devices))

        _t = time.time()
        task = Task()
        # task.ai_channels.add_ai_thrmcpl_chan("cDAQ9188-1B51060Mod1/ai0:2",
        task.ai_channels.add_ai_thrmcpl_chan("cDAQ9188-1B51060Mod1/ai0:2",
                                             name_to_assign_to_channel="thermocouples",
                                             max_val=1200, min_val=0,
                                             units=nidaqmx.constants.TemperatureUnits.DEG_C,
                                             thermocouple_type=nidaqmx.constants.ThermocoupleType.N)
        task.start() # Starting the task prevents read() from having to start and stop the task repeatedly. 5X speedup!
        print(time.time() - _t)
        # task.timing.cfg_samp_clk_timing(100, active_edge=Edge.RISING, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=1)
        print("Setting clock timing.")
        self.tasks["thermocouple"] = task


    def __del__(self) -> None:
        """
        Destructor to ensure that all tasks are closed.
        """
        self.close()

    def close(self):
        if self.f is not None:
            self.f.close()
            self.f = None
            print("NIDAQ file closed.")
        try:
            for task in self.tasks.values():
                task.close()
                print("NIDAQ tasks closed.")
            self.tasks = {}
        except Exception as e:
            print(e)
        return


    def take_measurement(self, module):
        """
        Take a measurement, using the task keyed by module.
        """
        # _t = time.time()
        data = self.tasks[module].read()
        # read_data = self.tasks[module].read(number_of_samples_per_channel=1)
        # data = []
        # for sublist in read_data:
        #     for item in sublist:
        #         data.append(item)
        # print(time.time() - _t)
        time_ = datetime.now()
            # datetime_str = time_.strftime('%Y_%m_%d_%H_%M_%S_%f')[:-3] + ","
            #
            # if self.start_time is None:
            #     self.start_time = time.time()
            #     time_since_start_str = str(0) + ","
            # else:
            #     time_since_start_str = str(time.time() - self.start_time) + ","
            #
            # temp_str = ",".join([str(temp) for temp in data])
            # self.f.write(datetime_str + time_since_start_str + temp_str + "\n")
            # self.f.flush()
        # print(data)
        return [module, data, time_]

    def take_temp_measurement(self):
        """
        Convenience function to take a temperature measurement.
        """
        measurement = self.take_measurement("thermocouple")
        return measurement

    def get_temp_data(self):
        """ Return the temperature saved data. """
        return self.saved_data["thermocouple"]

if __name__ == "__main__":
    controller = NIDAQController()
    while True:
        _t = time.time()
        print(controller.take_temp_measurement())
        print(time.time() - _t, " seconds taken.")

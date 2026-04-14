from north_c9.controller import C9Controller
from north_c9.axis import RevoluteAxis
import atexit

UVBoxConfig = {
    'axis_number': 5,
    'device_serial': 'FT2URZ3N', # 'FT2UPDM8',
    'velocity_counts': 1200,
    'acceleration_counts': 2000,
    'max_position': 601,
    'max_current': 2000,
    'uv_relay_number': 2,
    'door_switch_number': 7,
}


class UVBox:
    def __init__(self, config, UR_arm):  # requires a UR robot arm
        for k, v in config.items():
            self.__setattr__(k, v)
        self.UR_arm = UR_arm
        # self.controller = C9Controller(device_serial=self.device_serial, use_joystick=False, verbose=True)
        self.controller = C9Controller(device_serial="FT2URZ3N")
        self.door_axis = RevoluteAxis(self.controller, axis=self.axis_number, velocity_counts=self.velocity_counts, acceleration_counts=self.acceleration_counts, max_position=self.max_position, max_current=self.max_current)


        self.home_door()

        # turn off lamp at start
        self.turn_off_lamp()
        atexit.register(self.shutdown)

    def home_door(self):
        self.door_axis.move(1200, relative=True)

    def open_door(self):
        self.turn_off_lamp()
        self.door_axis.move(-500, relative=True)

    def close_door(self):
        self.door_axis.move(500, relative=True)

    def turn_on_lamp(self):
        pass
        # while self.UR_arm.get_digital_in(nb=7):  # true is door is open
        #     self.close_door()
        # self.UR_arm.set_digital_out(self.uv_relay_number, True)

    def turn_off_lamp(self):
        pass
        # self.UR_arm.set_digital_out(self.uv_relay_number, False)

    def shutdown(self):
        self.close_door()
        self.turn_off_lamp()


if __name__ == "__main__":
    uv_box = UVBox(UVBoxConfig, None)
    uv_box.open_door()
    uv_box.close_door()


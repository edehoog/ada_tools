from packages.flir.ada_tools.flir.flir import Flir
import matplotlib.pyplot as plt
import time
import cv2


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

if __name__ == "__main__":
    flir = Flir(camera_name="A", config=default_flir_camera_config, emulate=False)
    ax = plt.subplot(1, 1, 1)
    im_container = None
    while True:
        _t = time.time()
        image_data = flir.acquire_image(return_nd_array=True)
        flir.cam.EndAcquisition()
        print(time.time() - _t, " seconds to take picture.")
        # print(image_data)
        image_data = image_data[400:2700, 1500:3300]
        _t = time.time()
        converted_image = cv2.cvtColor(image_data, cv2.COLOR_BAYER_RG2BGR)
        # converted_image = cv2.cvtColor(image_data, cv2.COLOR_BAYER_RG2RGB)
        if im_container is None:
            im_container = ax.imshow(converted_image)
        else:
            im_container.set_data(converted_image)
            plt.pause(0.01)
        print(time.time() - _t, " seconds to process.")
        # plt.show()
    # def acquire_image(self, return_nd_array=False):
    #
    # Flir.single_capture(file_name=file_name, file_path=file_path)
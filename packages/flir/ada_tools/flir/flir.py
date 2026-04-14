import os
import logging
from datetime import datetime
import json
import time

logger = logging.getLogger(__name__)

PYSPIN_IMPORTED = False

try:
    import PySpin
    PYSPIN_IMPORTED = True
except ModuleNotFoundError as e:
    logger.error(e)
    logger.warning('Pyspin not installed, setting FLIR_CAMERA flag to False. See robot documentation for details.')


class Flir(object):
    """
    Class wrapper around the PySpinnaker wrapper for the C++ Flir api
    """
    def __init__(self, camera_name, config, emulate=False):
        if not emulate:
            # Retrieve singleton reference to system object
            self.system = PySpin.System.GetInstance()

            # Retrieve list of cameras from the system
            self.cam_list = self.system.GetCameras()

        self.emulate = emulate
        # initialize metadata with the config file
        self.config = config

        self.metadata = {}

        # explicit declaration of image settings from metadata
        self.exposure_time = self.config["EXPOSURE"].get("EXPOSURE_TIME")
        self.exposure_auto = self.config["EXPOSURE"].get("AUTO")
        self.trigger_width = self.config["EXPOSURE"].get("TRIGGER_WIDTH")

        try:
            self.pixel_format = self.config["PIXEL_FORMAT"]
        except Exception:
            logger.warning(f'No value is provided for pixel_format')

        # newest setting
        self.color_transformation_enable = self.config["MISC"].get("COLOR_TRANSFORMATION_ENABLE")

        self.gain_auto = self.config["GAIN"].get("AUTO")
        self.gain = self.config["GAIN"].get("GAIN")
        self.white_balance_auto = self.config["WHITE_BALANCE"].get("AUTO")
        if not emulate:
            # initialize each camera
            for cam in self.cam_list:
                self._init_camera(cam=cam, camera_name=camera_name)
            # apply image settings
            self._image_config()

    def add_metadata(self, data: dict):
        try:
            self.metadata = {**self.metadata, **data}
        except:
            logger.warning(f'No data was passed')

    def _init_camera(self, cam, camera_name):
        """
        initializes the camera specified
        :param cam: camera object
        :param camera_name: name of the camera specified in the config to initialize
        :return:
        """

        nodemap_tldevice = cam.GetTLDeviceNodeMap() # get Transport Layer node map
        node_device_serial_number = PySpin.CStringPtr(nodemap_tldevice.GetNode('DeviceSerialNumber')) # get the ser number node
        device_serial_number = node_device_serial_number.GetValue() # get the ser number

        # check if the ser number matches that of the camera to be used
        for key, val in self.config["CAMERA_SERIALS"].items():
            if key == camera_name and val == str(device_serial_number):
                self.cam = cam
                try:
                    self.cam.Init()

                except AttributeError:
                    print('Camera failed to initialize')

    def acquire_image(self, return_nd_array=False):
        """"
        Acquire and save an image
        """""
        if not self.emulate:
            try:
                self.config["time stamp"] = datetime.now().strftime(self.config["MISC"]["DATE_FORMAT"]) # acquire the image time stamp
                # needed to give it time to adjust exposure
                self.cam.BeginAcquisition()  # begin acquisition
                time.sleep(0.3)
                self.cam.EndAcquisition()

                self.cam.BeginAcquisition()  # begin acquisition
                image_result = self.cam.GetNextImage()  # grab the first image in the buffer

                # check if the image is successfully taken
                if image_result.IsIncomplete():
                    print('Image incomplete with image status %d ...' % image_result.GetImageStatus())
                    return False  # image unsuccessfully taken

                if return_nd_array:
                    image = image_result.GetNDArray()
                    return image
                else:
                    #  Save image
                    file_path = os.path.join(self.file_path, self.file_name + self.config["IMAGE_FILE_FORMAT"])
                    image_result.Save(file_path)  # save the image

                #  Release image
                image_result.Release()  # flush the buffer

                #  End acquisition
                self.cam.EndAcquisition()

                return True

            except AttributeError:
                print('No camera selected, please select a camera with: select_cam(camera_name)')
                return False  # image unsuccessfully taken

        elif return_nd_array:
            return [[0, 0], [0, 0]]
        else:
            import shutil
            file_src = os.path.dirname(__file__)
            file_src = os.path.join(file_src, 'do_not_delete.py')
            file_path = os.path.join(self.file_path, self.file_name + self.config["IMAGE_FILE_FORMAT"])
            shutil.copy(file_src, file_path)

    def acquire_multiple_image(self, n):
        """"
        Acquire and save a number of images
        :param n: number of images to capture
        """
        self.cam.BeginAcquisition()  # begin acquisition
        for i in range(n):
            self.config["time stamp"] = datetime.now().strftime(
                self.config["MISC"]["DATE_FORMAT"])  # acquire the image time stamp

            image_result = self.cam.GetNextImage()  # grab the first image in the buffer

            # check if the image is successfully taken
            while image_result.IsIncomplete():
                print('Image incomplete with image status %d ...' % image_result.GetImageStatus())
            #  Save image
            image_result.Save(os.path.join(self.file_path, datetime.now().strftime("%M-%S-%f") + self.config[
                "IMAGE_FILE_FORMAT"]))  # save the image
            self._write_metadata_()
        self.cam.EndAcquisition()
        return True  # images has been sucessfully taken

    def continuous_capture(self, file_name, file_path, total_time):
        """
        continuously capture images for the desired amount of time
        :param file_name: name of the image
        :param file_path: path of the image
        :param total_time: amount of time to image for
        :return:
        """
        self.file_path = file_path
        self.file_name = file_name

        self.cam.BeginAcquisition()  # begin acquisition
        start_time = datetime.now()
        i = 0
        while (datetime.now() - start_time).total_seconds() < total_time:
            self.config["time stamp"] = datetime.now().strftime(
                self.config["MISC"]["DATE_FORMAT"])  # acquire the image time stamp

            image_result = self.cam.GetNextImage()  # grab the first image in the buffer

            # check if the image is successfully taken
            while image_result.IsIncomplete():
                print('Image incomplete with image status %d ...' % image_result.GetImageStatus())
            #  Save image
            image_result.Save(os.path.join(
                self.file_path, str(i) + '_' + datetime.now().strftime("%M-%S-%f") + self.config[
                    "IMAGE_FILE_FORMAT"]))  # save the image
            self._write_metadata_()
            print(i)
            i += 1
        self.cam.EndAcquisition()

    def multiple_capture(self, file_name, file_path, n=100, metadata=None):
        # set the file name
        self.file_name = file_name
        self.file_path = file_path
        try:
            # write the metadata if the image is successfully taken
            if self.acquire_multiple_image(n):
                if metadata is not None:
                    self.config["MISC"] = metadata
            else:
                logger.warning('Unable to acquire image, image not taken.')
        except Exception as e:
            logger.error(e)
            logger.warning('Unable to acquire image, image not taken.')

    def single_capture(self, file_name, file_path, return_nd_array=False):
        """
        captures a single image and creates a JSON file of the metadata for a picture
        :param file_name: name of the image
        :param file_path: path of the image
        """
        # set the file name
        self.file_name = file_name
        self.file_path = file_path

        attempts = 0
        while attempts < 3:
            attempts = attempts + 1
            if self.acquire_image(return_nd_array=return_nd_array) is True:
                self._write_metadata_()
                break
            else:
                print('Unable to acquire images')

    def _write_metadata_(self):
        """
        write the appropriate metadata to a JSON file
        """
        data = {**self.config, **self.metadata}

        # Write the dictionary to a JSON file
        with open(self.file_path + '\\' + self.file_name + '.json', 'w') as file:
            file.write(json.dumps(data, default=str, indent=2))

    def _image_config(self):
        """
         Applies camera settings from the config file
         camera settings are adjusted by changing the values of the respective nodes
         """
        # acquire genICam nodemap, where all the camera settings are stored
        genICam_nodemap = self.cam.GetNodeMap()

        # apply image settings

        # set white balance
        # Adjust manual exposure settings
        if self.gain_auto == 'off':
            self._set_node_value(node_name='GainAuto', node_map=genICam_nodemap, value=0,
                                 node_val_type='enumeration')
            self._set_node_value(node_name='Gain', node_map=genICam_nodemap,
                                 value=self.gain,
                                 node_val_type='enumeration')
        # Adjust automatic exposure settings
        else:
            if self.gain_auto == 'single':
                self._set_node_value(node_name='GainAuto', node_map=genICam_nodemap, value=1,
                                     node_val_type='enumeration')
            elif self.gain_auto == 'continuous':
                self._set_node_value(node_name='GainAuto', node_map=genICam_nodemap, value=2,
                                     node_val_type='enumeration')
            else:
                raise Exception('Desired exposure mode does not exist')

        if self.white_balance_auto == 'off':
            self._set_node_value(node_name='BalanceWhiteAuto', node_map=genICam_nodemap, value=0,
                                 node_val_type='enumeration')
            self._set_node_value(node_name="BalanceRatioSelector", node_map=genICam_nodemap, value=1,
                                 node_val_type='enumeration')
            self._set_node_value(node_name="BalanceRatio", node_map=genICam_nodemap,
                                 value=self.config["WHITE_BALANCE"].get("BLUE_VAL"),
                                 node_val_type='enumeration')
            self._set_node_value(node_name="BalanceRatioSelector", node_map=genICam_nodemap, value=0,
                                 node_val_type='enumeration')
            self._set_node_value(node_name="BalanceRatio", node_map=genICam_nodemap,
                                 value=self.config["WHITE_BALANCE"].get("RED_VAL"),
                                 node_val_type='enumeration')

        # Adjust automatic exposure settings
        else:
            if self.white_balance_auto == 'single':
                self._set_node_value(node_name='BalanceWhiteAuto', node_map=genICam_nodemap, value=1,
                                     node_val_type='enumeration')
            elif self.white_balance_auto == 'continuous':
                self._set_node_value(node_name='BalanceWhiteAuto', node_map=genICam_nodemap, value=2,
                                     node_val_type='enumeration')
            else:
                raise Exception('Desired exposure mode does not exist')

        # Adjust manual exposure settings
        if self.exposure_auto == 'off':
            self._set_node_value(node_name='ExposureAuto', node_map=genICam_nodemap, value=0,
                                 node_val_type='enumeration')
            if self.exposure_time:
                self._set_node_value(node_name='ExposureMode', node_map=genICam_nodemap, value=1,
                                     node_val_type='enumeration')
                self._set_node_value(node_name='ExposureTime', node_map=genICam_nodemap, value=self.exposure_time,
                                     node_val_type='float')
            elif self.trigger_width:
                self._set_node_value(node_name='ExposureMode', node_map=genICam_nodemap, value=2,
                                     node_val_type='enumeration')

        # Adjust automatic exposure settings
        else:
            if self.exposure_auto == 'single':
                self._set_node_value(node_name='ExposureAuto', node_map=genICam_nodemap, value=1,
                                     node_val_type='enumeration')
            elif self.exposure_auto == 'continuous':
                self._set_node_value(node_name='ExposureAuto', node_map=genICam_nodemap, value=2,
                                     node_val_type='enumeration')
            else:
                raise Exception('Desired exposure mode does not exist')

        # set the height and width
        try:
            # set the vertical and horizontal binning to 1 to be able to set the maximum width and height
            self._set_node_value(node_name='Binning Horizontal', node_map=genICam_nodemap, value=1,
                                 node_val_type='integer')
            self._set_node_value(node_name='Binning Vertical', node_map=genICam_nodemap, value=1,
                                 node_val_type='integer')

            # set the height and width
            self._set_node_value(node_name='Height', node_map=genICam_nodemap,
                                 value=self.config["IMAGE_RESOLUTION"]["HEIGHT"], node_val_type='integer')
            self._set_node_value(node_name='Width', node_map=genICam_nodemap,
                                 value=self.config["IMAGE_RESOLUTION"]["WIDTH"], node_val_type='integer')
        except Exception as err:
            logger.warning(err)

        # Set Pixel Format
        if self.pixel_format == 'BayerRG8':
            if self.cam.PixelFormat.GetAccessMode() == PySpin.RW:
                pixel_format_node = PySpin.CEnumerationPtr(genICam_nodemap.GetNode('PixelFormat'))
                self.cam.PixelFormat.SetValue(PySpin.PixelFormat_BayerRG8)
                logger.info('Pixel format set to %s...' % self.cam.PixelFormat.GetCurrentEntry().GetSymbolic())

    def _set_node_value(self, node_name, node_map, value, node_val_type):
        """
        writes desired values to the specified node
        :param node_name: name of the node to set the value of
        :param node_map: node map where the node resides
        :param value: value of the node to set
        :param node_val_type: the type of the node value pointer
        :return:
        """
        # nodes of type enumeration have values of type: Integer
        if node_val_type == 'enumeration':
            node = PySpin.CEnumerationPtr(node_map.GetNode(node_name))
            if PySpin.IsAvailable(node) and PySpin.IsWritable(node):
                # try to set value of node by Value or IntValue,
                # other types may exist and have not been implemented as a result
                node.SetIntValue(value)
                self.config[node_name] = str(node.GetCurrentEntry().GetSymbolic())
                logger.debug(str(node.GetCurrentEntry().GetSymbolic()))
                return True  # node value was set

        # nodes of type float have values of type: Float
        elif node_val_type == 'float':
            node = PySpin.CFloatPtr(node_map.GetNode(node_name))
            if PySpin.IsAvailable(node) and PySpin.IsWritable(node):
                node.SetValue(value)
                self.config[node_name] = str(node.GetValue())
                logger.debug(str(node.GetValue()))
                return True  # node value was set

        # nodes of type integer have valyes of type: Integer
        elif node_val_type == 'integer':
            node = PySpin.CIntegerPtr(node_map.GetNode(node_name))
            if PySpin.IsAvailable(node) and PySpin.IsWritable(node):
                node.SetValue(value)
                self.config[node_name] = str(node.GetValue())
                logger.debug(str(node.GetValue()))

        # unaccounted for node value type, add additional conditionals
        else:
            logger.warning("Node value was not set")
            return False  # node value was not set

    def get_device_info(self):
        """
        write the device information of the camera from the transport
        layer to the metadata dict

        """
        nodemap = self.cam.GetTLDeviceNodeMap()
        node_device_information = PySpin.CCategoryPtr(nodemap.GetNode('DeviceInformation'))
        if PySpin.IsAvailable(node_device_information) and PySpin.IsReadable(node_device_information):
            features = node_device_information.GetFeatures()
            for feature in features:
                node_feature = PySpin.CValuePtr(feature)
                self.config["DEVICE_INFO"] = {
                    node_feature.GetName(): node_feature.ToString() if PySpin.IsReadable(
                        node_feature) else 'Node not readable'
                }


if __name__ == '__main__':
    config = {
        "FILE_SUFFIX": (
            f'spincoated_slide_before_annealing', f'spincoated_slide_after_annealing',
            f'spincoated_slide_after_annealing'),
        "OFFSETS": [0],
        "CAMERA_MODEL": "FLIR Blackfly S Mono 12 MP USB3 Vision (Sony IMX226)",
        "CAMERA_SERIALS": {
            "A": "18384179",
            "B": "18474559",
        },
        "IMAGE_FILE_FORMAT": ".jpg",
        "IMAGE_RESOLUTION": {
            "HEIGHT": 3000,
            "WIDTH": 4000
        },
        "PIXEL_FORMAT": "BayeRG8",
        "EXPOSURE": {
            "AUTO": "continuous",
            # Below are only in effect if "AUTO" is "off"
            "TRIGGER_WIDTH": False,
            "EXPOSURE_TIME": 3000  # ms
        },
        "WHITE_BALANCE": {
            "AUTO": "off",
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

    flir = Flir(camera_name='A', config=config, emulate=True)
    flir.single_capture(file_name='alex', file_path='/Users/alexproskurin/PycharmProjects/ada_tools/packages/flir/ada_tools/flir')
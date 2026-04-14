import unittest
import time
import logging
import statistics
from ada_tools.bruker_xrf import XRF
import os


class StaticXRF(unittest.TestCase):

    def test_results_to_quant(self):
        test_str = b'Quant=Au,L-Serie,0.4\r\nQuant=Cl,K-Serie,0.5\r\nQuant=Rh,K-Serie,0\r\n'
        output = XRF.results_to_quant(test_str)
        print(output)
        self.assertDictEqual(output, dict(Au=0.4, Cl=0.5, Rh=0))

    def test_elements_to_parameter(self):
        para_str = 'ResultType=quantification\r\n'
        output = XRF.elements_to_parameter_string(para_str, ['Au', 'Cl'])
        print(output)
        self.assertEqual(output, 'ResultType=quantification\r\nElement=Au\r\nElement=Cl\r\n')

class TestXRF(unittest.TestCase):
    xrf = None

    def setUp(self) -> None:
        logging.basicConfig(level=logging.DEBUG)

    @classmethod
    def setUpClass(cls) -> None:
        cls.xrf = XRF()

    def test_move_to_eject(self):
        self.xrf.move_to_eject()

    def test_move_to_load(self):
        self.xrf.move_to_load()

    def test_open_close_door(self):
        self.xrf.open_door()
        time.sleep(3)
        self.xrf.close_door()

    def test_xray_status(self):
        status = self.xrf.XRayTubeGetState(1)
        status = {
            'voltage': status[0],
            'current': status[1],
            'filter': status[2],
            'shutter': status[3]
        }
        print(status)

    @unittest.skip
    def test_image(self):
        self.xrf.move_to_load()
        for im_type in XRF.IMAGE_TYPE.keys():
            image = self.xrf.get_camera_image(im_type)
            image.show()

    def test_measure_point(self):
        xrf_point = self.xrf.measure_point(0, 0)
        dir = r"C:\data\test"

        xrf_point.spectra.to_file(os.path.join(dir))
        xrf_point.image_10X.to_file(os.path.join(dir))
        xrf_point.image_100X.to_file(os.path.join(dir))

    def test_camera(self):
        print("test finished")

    # @unittest.skip
    def test_measure_line(self):
        xrf_points = self.xrf.measure_line([0, -10], [0, 10], 3, ['Au', 'Cl'])
        dir = r"C:\data\test"

        for i, point in enumerate(xrf_points):
            point.spectra.to_file(os.path.join(dir))
            point.image_10X.to_file(os.path.join(dir))
            point.image_100X.to_file(os.path.join(dir))






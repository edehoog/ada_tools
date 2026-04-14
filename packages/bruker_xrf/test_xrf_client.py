import unittest
import time
import logging
import statistics
from ada_tools.bruker_xrf import XRFComms
import os


class TestXRF(unittest.TestCase):

    def setUp(self) -> None:
        logging.basicConfig(level=logging.DEBUG)

    def test_connect(self):
        xrf = XRFComms()

    def test_move_to_eject(self):
        xrf = XRFComms()
        xrf.move_to_eject()

    def test_move_to_load(self):
        xrf = XRFComms()
        xrf.move_to_load()

    def test_open_close_door(self):
        xrf = XRFComms()
        xrf.open_door()
        time.sleep(3)
        xrf.close_door()

    def test_measure_point(self):
        xrf = XRFComms()
        xrf.move_to_load()
        xrf.MoveStageToXY(X=xrf.x(), Y=xrf.y() + 15, Wait=True)
        xrf.MoveStageToZ(Z=xrf.z() + 23, Wait=True)

        xrf_point = xrf.measure_point(0, y=15)
        dir = r"C:\data\test\2020-11-16"

        xrf_point.spectra.to_file(os.path.join(dir))
        xrf_point.image_10X.to_file(os.path.join(dir))
        xrf_point.image_100X.to_file(os.path.join(dir))

    # def test_measure_line(self):
    #     xrf = XRFComms()
    #     spec, im10x, im100x = xrf.measure_line([0,-10], [0,10], 3)
    #     dir = r"C:\data\test"
    #
    #     for i, (sp, im1, im2) in enumerate(zip(spec, im10x, im100x)):
    #         with open(os.path.join(dir, f"spec_{i}.spx"), 'wb') as fp:
    #             fp.write(sp)
    #         with open(os.path.join(dir, f"image_10x_{i}.bmp"), 'wb') as fp:
    #             fp.write(im1)
    #         with open(os.path.join(dir, f"image_100x_{i}.bmp"), 'wb') as fp:
    #             fp.write(im2)





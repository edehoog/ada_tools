import ctypes
from ctypes import POINTER, c_long, c_char, byref, c_double, c_char_p
import logging
import time
from threading import Lock
logger = logging.getLogger(__name__)

class IviumLib():
    def __init__(self):
        self.lock = Lock()
        self.lib = ctypes.WinDLL("./IVIUM_remdriver.dll")
        # Open the driver.
        self.open()

        self.select_device(1)
        self.connect()

        device_status = self.get_device_status()
        logger.info(f"Device status: {device_status}")

        serial_number = self.read_sn()
        logger.info(f"SN: {serial_number}")

    def test(self):
        self.set_cell_on()
        self.set_potential(0)
        potential = self.get_potential()
        logger.info(f"Potential: {potential}")
        current = self.get_current()
        logger.info(f"Current: {current}")
        self.set_potential(0.5)
        self.set_current(0.0005)
        self.set_cell_on(False)
        potential = self.get_potential()
        logger.info(f"Potential before start: {potential}")
        self.set_cell_on()
        potential = self.get_potential()
        logger.info(f"Potential after start: {potential}")
        t = time.time()
        current = self.get_current()
        logger.info(f"Current: {current}")
        logger.info(time.time() - t)
        current = self.get_current()
        logger.info(f"Current: {current}")
        self.set_cell_on(False)
        self.disconnect()


    def open(self):
        with self.lock:
            self.lib.IV_open.restype = c_long
            res = self.lib.IV_open()
            return res

    def close(self):
        with self.lock:
            self.lib.IV_close.restype = c_long
            res = self.lib.IV_close()
            return res

    def abort(self):
        with self.lock:
            self.lib.IV_abort.restype = c_long
            res = self.lib.IV_abort()
            return res

    def select_device(self, device_number=1):
        with self.lock:
            self.lib.IV_selectdevice.argtypes = [POINTER(c_long)]
            self.lib.IV_selectdevice.restype = c_long
            res = self.lib.IV_selectdevice(byref(c_long(device_number)))
            return res

    def get_device_status(self):
        with self.lock:
            self.lib.IV_getdevicestatus.restype = c_long
            res = self.lib.IV_getdevicestatus()
            return res

    def read_sn(self):
        with self.lock:
            self.lib.IV_readSN.argtypes = [c_char_p]
            self.lib.IV_readSN.restype = c_long
            p_serial_number = c_char_p("".encode("utf-8"))
            res = self.lib.IV_readSN(p_serial_number)
            serial_number = p_serial_number.value.decode("utf-8")
            return serial_number

    def connect(self):
        with self.lock:
            self.lib.IV_connect.argtypes = [POINTER(c_long)]
            self.lib.IV_connect.restype = c_long
            res = self.lib.IV_connect(byref(c_long(1)))
            return res

    def disconnect(self):
        with self.lock:
            self.lib.IV_connect.argtypes = [POINTER(c_long)]
            self.lib.IV_connect.restype = c_long
            res = self.lib.IV_connect(byref(c_long(0)))
            return res

    # test me
    def get_cell_status(self):
        self.lib.IV_getcellstatus.argtypes = [POINTER(c_long)]
        self.lib.IV_getcellstatus.restype = c_long
        dev_cell_status = c_long()
        res = self.lib.IV_getcellstatus(byref(dev_cell_status))
        return res

    def set_cell_on(self, state=True):
        with self.lock:
            self.lib.IV_setcellon.argtypes = [POINTER(c_long)]
            self.lib.IV_setcellon.restype = c_long
            res = self.lib.IV_setcellon(byref(c_long(int(state))))
            return res

    # test me
    def set_connection_mode(self, conn_mode=1):
        self.lib.IV_setconnectionmode.argtypes = [POINTER(c_long)]
        self.lib.IV_setconnectionmode.restype = c_long
        res = self.lib.IV_setconnectionmode(byref(c_long(conn_mode)))
        return res

    # test me
    def set_current_range(self, current_range_mode=0):
        self.lib.IV_setcurrentrange.argtypes = [POINTER(c_long)]
        self.lib.IV_setcurrentrange.restype = c_long
        res = self.lib.IV_setcurrentrange(byref(c_long(current_range_mode)))
        return res


    def set_potential(self, cell_potential=0):
        with self.lock:
            self.lib.IV_setpotential.argtypes = [POINTER(c_double)]
            self.lib.IV_setpotential.restype = c_long
            res = self.lib.IV_setpotential(byref(c_double(cell_potential)))
            return res

    def get_potential(self):
        with self.lock:
            self.lib.IV_getpotential.argtypes = [POINTER(c_double)]
            self.lib.IV_getpotential.restype = c_long
            cell_potential = c_double()
            res = self.lib.IV_getpotential(byref(cell_potential))
            return cell_potential.value

    def set_current(self, cell_current=0):
        with self.lock:
            self.lib.IV_setcurrent.argtypes = [POINTER(c_double)]
            self.lib.IV_setcurrent.restype = c_long
            res = self.lib.IV_setcurrent(byref(c_double(cell_current)))
            return res

    def get_current(self):
        with self.lock:
            self.lib.IV_getcurrent.argtypes = [POINTER(c_double)]
            self.lib.IV_getcurrent.restype = c_long
            cell_current = c_double()
            res = self.lib.IV_getcurrent(byref(cell_current))
            return cell_current.value

    # test me
    def set_potential_we2(self, cell_potential=0):
        self.lib.IV_setpotentialWE2.argtypes = [POINTER(c_double)]
        self.lib.IV_setpotentialWE2.restype = c_long
        res = self.lib.IV_setpotentialWE2(byref(c_double(cell_potential)))
        return res

    # test me
    def set_current_we2(self, cell_current=0):
        self.lib.IV_setcurrentWE2.argtypes = [POINTER(c_double)]
        self.lib.IV_setcurrentWE2.restype = c_long
        res = self.lib.IV_setcurrentWE2(byref(c_double(cell_current)))
        return res

    # test me
    def get_current_we2(self):
        self.lib.IV_getcurrentWE2.argtypes = [POINTER(c_double)]
        self.lib.IV_getcurrentWE2.restype = c_long
        cell_current = c_double()
        res = self.lib.IV_getcurrentWE2(byref(cell_current))
        return cell_current.value

    # test me
    def setbistatmode(self, bistat_mode=1):
        self.lib.IV_setbistatmode.argtypes = [POINTER(c_double)]
        self.lib.IV_setbistatmode.restype = c_long
        res = self.lib.IV_setbistatmode(byref(c_double(bistat_mode)))
        return res

    # test me
    def set_frequency(self, frequency=0):
        self.lib.IV_setfrequency.argtypes = [POINTER(c_double)]
        self.lib.IV_setfrequency.restype = c_long
        res = self.lib.IV_setfrequency(byref(c_double(frequency)))
        return res

    # test me
    def set_amplitude(self, amplitude=0):
        self.lib.IV_setamplitude.argtypes = [POINTER(c_double)]
        self.lib.IV_setamplitude.restype = c_long
        res = self.lib.IV_setamplitude(byref(c_double(amplitude)))
        return res

    # test me
    def set_filter(self, filter_mode=0):
        self.lib.IV_setfilter.argtypes = [POINTER(c_long)]
        self.lib.IV_setfilter.restype = c_long
        res = self.lib.IV_setfilter(byref(c_long(filter_mode)))
        return res

    # test me
    def set_stability(self, stability_mode=0):
        self.lib.IV_setstability.argtypes = [POINTER(c_long)]
        self.lib.IV_setstability.restype = c_long
        res = self.lib.IV_setstability(byref(c_long(stability_mode)))
        return res

    # test me
    def set_dac(self, channel_number=0, val=0):
        self.lib.IV_setdac.argtypes = [POINTER(c_long), POINTER(c_double)]
        self.lib.IV_setdac.restype = c_long
        res = self.lib.IV_setdac(byref(c_long(channel_number),
                                 byref(c_double(val))))
        return res

    # test me
    def get_adc(self, channel_number=0):
        self.lib.IV_getadc.argtypes = [POINTER(c_long), POINTER(c_double)]
        self.lib.IV_getadc.restype = c_long
        adc_val = c_double()
        res = self.lib.IV_getadc(byref(c_long(channel_number),
                                 byref(adc_val)))
        return adc_val.value

    # test me
    def set_mux_channel(self, channel_number=0):
        self.lib.IV_setmuxchannel.argtypes = [POINTER(c_long)]
        self.lib.IV_setmuxchannel.restype = c_long
        res = self.lib.IV_setmuxchannel(byref(c_long(channel_number)))
        return res

    # test me
    def set_digital_out(self, mask=0):
        self.lib.IV_setdigout.argtypes = [POINTER(c_long)]
        self.lib.IV_setdigout.restype = c_long
        res = self.lib.IV_setdigout(byref(c_long(mask)))
        return res

    # test me
    def get_digital_in(self, mask=0):
        self.lib.IV_getdigin.argtypes = [POINTER(c_long)]
        self.lib.IV_getdigin.restype = c_long
        digital_in = c_double(mask)
        res = self.lib.IV_getdigin(byref(digital_in))
        return digital_in.value

    # test me
    def read_method(self, filename=""):
        self.lib.IV_readmethod.argtypes = [c_char_p]
        self.lib.IV_readmethod.restype = c_long
        res = self.lib.IV_readmethod(c_char_p(filename.encode("utf-8")))
        return res

    # test me
    def save_method(self, filename=""):
        self.lib.IV_savemethod.argtypes = [c_char_p]
        self.lib.IV_savemethod.restype = c_long
        res = self.lib.IV_savemethod(c_char_p(filename.encode("utf-8")))
        return res

    # test me
    def set_method_parameter(self,
                             parameter_name="",
                             parameter_value=""):
        self.lib.IV_setmethodparameter.argtypes = [c_char_p, c_char_p]
        self.lib.IV_setmethodparameter.restype = c_long
        res = self.lib.IV_setmethodparameter(c_char_p(parameter_name.encode("utf-8")),
                                             c_char_p(parameter_value.encode("utf-8")))
        return res

    # test me
    def start_method(self, filename=""):
        self.lib.IV_startmethod.argtypes = [c_char_p]
        self.lib.IV_startmethod.restype = c_long
        res = self.lib.IV_startmethod(c_char_p(filename.encode("utf-8")))
        return res

    # test me
    def save_data(self, filename=""):
        self.lib.IV_savedata.argtypes = [c_char_p]
        self.lib.IV_savedata.restype = c_long
        res = self.lib.IV_savedata(c_char_p(filename.encode("utf-8")))
        return res

    # test me
    def get_data(self, index=0):
        self.lib.IV_getdata.argtypes = [POINTER(c_long),
                                        POINTER(c_double),
                                        POINTER(c_double),
                                        POINTER(c_double)]
        self.lib.IV_getdata.restype = c_long
        ind = c_long(index)
        x = c_double(0)
        y = c_double(0)
        z = c_double(0)
        res = self.lib.IV_getdata(byref(ind), byref(x), byref(y), byref(z))
        return x.value, y.value, z.value

    # test me
    def get_data_from_line(self, index=0, scan_num=0):
        self.lib.IV_getdatafromline.argtypes = [POINTER(c_long),
                                                POINTER(c_long),
                                                POINTER(c_double),
                                                POINTER(c_double),
                                                POINTER(c_double)]
        self.lib.IV_getdatafromline.restype = c_long
        ind = c_long(index)
        scan_num = c_long(scan_num)
        x = c_double(0)
        y = c_double(0)
        z = c_double(0)
        res = self.lib.IV_getdatafromline(byref(ind),
                                          byref(scan_num),
                                          byref(x),
                                          byref(y),
                                          byref(z))
        return x.value, y.value, z.value

    # test me
    def n_data_points(self):
        self.lib.IV_Ndatapoints.argtypes = [POINTER(c_long)]
        self.lib.IV_Ndatapoints.restype = c_long
        n = c_long(0)
        res = self.lib.IV_Ndatapoints(byref(n))
        return n.value

    # test me
    def get_current_trace(self, num_points=0, rate=0):
        self.lib.IV_getcurrenttrace.argtypes = [POINTER(c_long),
                                                POINTER(c_double),
                                                POINTER(c_double)]
        self.lib.IV_getcurrenttrace.restype = c_long
        n = c_long(num_points)
        r = c_double(rate)
        values = (c_double*num_points)()
        res = self.lib.IV_getcurrenttrace(byref(n),
                                         byref(r),
                                         byref(values))
        return values[:]

    # test me
    def get_potential_trace(self, num_points=0, rate=0):
        self.lib.IV_getpotentialtrace.argtypes = [POINTER(c_long),
                                                  POINTER(c_double),
                                                  POINTER(c_double)]
        self.lib.IV_getpotentialtrace.restype = c_long
        n = c_long(num_points)
        r = c_double(rate)
        values = (c_double*num_points)()
        res = self.lib.IV_getpotentialtrace(byref(n),
                                            byref(r),
                                            byref(values))
        return values[:]

    # test me
    def get_current_we2_trace(self, num_points=0, rate=0):
        self.lib.IV_getcurrentwe2trace.argtypes = [POINTER(c_long),
                                                   POINTER(c_double),
                                                   POINTER(c_double)]
        self.lib.IV_getcurrentwe2trace.restype = c_long
        n = c_long(num_points)
        r = c_double(rate)
        values = (c_double*num_points)()
        res = self.lib.IV_getcurrentwe2trace(byref(n),
                                             byref(r),
                                             byref(values))
        return values[:]

    # test me
    def we32_set_offset(self, index, value):
        self.lib.IV_we32setoffset.argtypes = [POINTER(c_long),
                                              POINTER(c_double)]
        self.lib.IV_we32setoffset.restype = c_long
        i = c_long(index)
        v = c_double(value)
        res = self.lib.IV_we32setoffset(byref(i), byref(v))
        return res

    # test me
    def we32_set_channel(self, index):
        self.lib.IV_we32setchannel.argtypes = [POINTER(c_long)]
        self.lib.IV_we32setchannel.restype = c_long
        i = c_long(index)
        res = self.lib.IV_we32setchannel(byref(i))
        return res

    # test me
    def we32_set_offsets(self, channels, values):
        self.lib.IV_we32setoffsets.argtypes = [POINTER(c_long),
                                               POINTER(c_double)]
        self.lib.IV_we32setoffsets.restype = c_long
        chans = c_long(channels)
        values = (c_double*channels)(*values)
        res = self.lib.IV_we32setoffsets(byref(channels), byref(values))
        return res

    # test me
    def we32_set_offsets(self, channels):
        self.lib.IV_we32setoffsets.argtypes = [POINTER(c_long),
                                               POINTER(c_double)]
        self.lib.IV_we32setoffsets.restype = c_long
        chans = c_long(channels)
        values = (c_double*channels)()
        res = self.lib.IV_we32setoffsets(byref(channels), byref(values))
        return values[:]

    # test me
    def we32_read_currents(self):
        self.lib.IV_we32readcurrents.argtypes = [POINTER(c_double)]
        self.lib.IV_we32readcurrents.restype = c_long
        values = (c_double*32)()
        res = self.lib.IV_we32readcurrents(byref(values))
        return values[:]

if __name__ == "__main__":
    # local test
    logging.basicConfig(level=logging.INFO)
    ilib = IviumLib()
    ilib.test()
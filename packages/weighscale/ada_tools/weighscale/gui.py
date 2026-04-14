import sys
import os
import time
import numpy as np
from PyQt5.QtCore import pyqtSignal, Qt, QObject, QThread, QCoreApplication
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QSizePolicy, QMessageBox, QPushButton
from PyQt5.QtGui import QFont
from ada_tools.weighscale.weighscale import WeighStationScientech
import queue
import logging
logger = logging.getLogger(__name__)


def weighscale_gui(weighscale: WeighStationScientech, compounds: queue.Queue):
    compounds_q = compounds
    try:
        current_compound = compounds_q.get(block=False)
        mass_requested = np.around(current_compound.get("requested"), decimals=4)
        name = current_compound.get("name")
    except queue.Empty:
        logger.debug(f'GUI: Ran put of compounds')

    class Worker(QObject):
        update = pyqtSignal(str)
        exception = pyqtSignal(str)

        def __init__(self):
            super(Worker, self).__init__()
            self._is_running = True

        def get_mass(self):
            while self._is_running:
                mass = str(np.around(weighscale.read_raw(), decimals=4))
                self.update.emit(mass)

        def stop(self):
            self._is_running = False

    class Window(QWidget):
        def __init__(self, *args, **kwargs):
            QWidget.__init__(self, *args, **kwargs)
            self.layout = QVBoxLayout(self)
            mass = str(np.around(weighscale.read_raw(), decimals=4))
            # title
            title = QLabel(f'Compound: {name}\n'
                           f'Requested mass: {mass_requested} g\n', parent=self)
            title.setFont(QFont('Helvetica', 30))
            title.setAlignment(Qt.AlignLeft)
            # dynamic label
            self.label = QLabel(f'mass')
            self.label.setFont(QFont('Helvetica', 60, QFont.Bold))
            self.label.setObjectName(str(mass))
            self.label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.label.setAlignment(Qt.AlignRight)
            # add tare button
            self.button_tare = QPushButton("TARE", self)
            self.button_record = QPushButton("DONE", self)
            # layout creation
            self.layout.addWidget(title)
            self.layout.addWidget(self.label)
            self.layout.addWidget(self.button_tare)
            self.layout.addWidget(self.button_record)
            self.start_worker()

        def start_worker(self):
            self.obj = Worker()
            self.thread = QThread()
            self.obj.moveToThread(self.thread)
            self.obj.update.connect(self.on_update)
            self.obj.exception.connect(self.on_exception)
            self.thread.started.connect(self.obj.get_mass)
            self.button_tare.clicked.connect(self.tare)
            self.button_record.clicked.connect(self.exit)
            self.thread.start()

        def on_exception(self, msg):
            QMessageBox.warning(self, "Something went wrong: ", msg)

        @staticmethod
        def _r_func(value, mass_requested, ramp=0.1):
            if value/mass_requested < (1-ramp) or value/mass_requested > (1+ramp):
                return 255
            elif value <= mass_requested:
                return int(-(255/ramp) * (value-mass_requested)/mass_requested)
            elif value > mass_requested:
                return int((255/ramp) * (value-mass_requested)/mass_requested)

        @staticmethod
        def _g_func(value, mass_requested, ramp=0.1):
            if value / mass_requested < (1 - ramp) or value / mass_requested > (1 + ramp):
                return 0
            elif value <= mass_requested:
                return int((255 / ramp) * (value - (1-ramp) * mass_requested) / mass_requested)
            elif value > mass_requested:
                return int(-(255 / ramp) * (value - (1+ramp) * mass_requested) / mass_requested)

        def on_update(self, value: str):
            value = float(value)
            R = self._r_func(value, mass_requested)
            G = self._g_func(value, mass_requested)
            B = 0
            self.label.setText(f'{value} g')
            self.label.setFont(QFont('Helvetica', 60, QFont.Bold))
            self.label.setStyleSheet(f"color: rgb({R}, {G}, {B});")

        def exit(self):
            self.obj.stop()
            self.thread.quit()
            self.thread.wait()
            app.closeAllWindows()

        def tare(self):
            weighscale.tare(tare_delay=0.1)

    app = QApplication(sys.argv)
    win = Window()
    win.resize(500, 50)
    win.show()
    app.exec_()
    app.quit()


if __name__ == "__main__":
    compounds = queue.Queue()
    compounds.put({'name': 'ETTMP',
                   'requested': 1.4})
    ws = WeighStationScientech(serial_port='COM4', emulate=True)
    ws.tare()
    weighscale_gui(ws, compounds=compounds)
    print('haha')
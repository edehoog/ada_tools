from ada_tools.ivium_potentiostat.ivium_library import IviumLib
import logging

logger = logging.getLogger(__name__)

class IviumControlObject(IviumLib):
    def __init__(self):
        super().__init__()
        self.is_running = True

    def __del__(self):
        self.shutdown()

    def shutdown(self):
        self.set_cell_on(False)
        self.disconnect()

    def set_iv(self, i, v):
        self.set_current(i)
        self.set_potential(v)
        self.set_cell_on()

    def read_iv(self):
        v = self.get_potential()
        i = self.get_current()
        return i, v

if __name__ == "__main__":
    ico = IviumControlObject()
    logger.info(ico.read_iv())
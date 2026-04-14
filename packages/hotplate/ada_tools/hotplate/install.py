# import pip
from pip._internal import main

def install_whl(path):
    # pip.main(['install', path])
    main(['install', path])

install_whl("pyspin/spinnaker_python-1.25.0.52-cp36-cp36m-win_amd64.whl")
# install_whl("pyspin/spinnaker_python-2.0.0.147-cp38-cp38-win32.whl")
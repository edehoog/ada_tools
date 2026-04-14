# Contains default configuration items, can be overwritten by using user_config.py
# should not be referenced, use processing.py
from pathlib import Path
from datetime import datetime
import os
import logging

# Used for path generation only, should not be referenced
_HOME = str(Path.home())
_BASE_PATH = os.path.join(_HOME, "zb-data")
_DATE_FORMAT = '%Y-%m-%d_%H-%M-%S'
_CAMPAIGN_NAME = f'{datetime.now().strftime(_DATE_FORMAT)}'
_FOLDER_PATH = os.path.join(_BASE_PATH, _CAMPAIGN_NAME)
_DEFAULT = True

# set the FTDI serial number for the Zippleback N9
os.environ["ADA_DEVICE_SERIAL"] = "A505PCDG"  # "FT2O04K8"
os.environ["DEV_BOARD_DEVICE_SERIAL"] = "FT2URZ3N"
# COM PORT 8 is temp controller at the moment


# for filtering log messages
class ConsoleFilter(logging.Filter):
    def __init__(self, param=None):
        self.param = param

    def filter(self, record):
        if self.param is None:
            allow = True
        else:
            allow = True
            try:
                for attr, f in self.param:
                    if f in getattr(record, attr):
                        allow = False
                        break
            except:
                pass
        return allow


# Controls the actions of the robot
control_config = {
    # data options, primarily for testing purposes
    "CAMPAIGN": {
        "DESCRIPTION": "",
        "OWNER": "",
        "OPTIMIZER": {
        },
        "DATA_PROCESSOR": {},
        "CONTINUE_CAMPAIGN": r"",
    },
    "EMULATE": {
        "CONDUCTIVITY": False,
        "SPECTROMETRY": False,
        "FLIR_CAMERA": False,
        "WEIGH": False,
        "ARDUINO": False
    },
    "MONITORING": (
        # "RECORD_VIDEO",
        # "STREAM_VIDEO",
        # "MONGODB",
    ),
    "CONTROL": (
        # Order is important for some operations!
        # "MIX_CHEMICALS",
        # "SPIN_COAT",
        # "FLIR_CAMERA",
        # "ANNEAL_AND_COOL",
        # "FLIR_CAMERA",
        # "SPECTROMETRY",
        # "CONDUCTIVITY",
    )
}

parameter_config = {
    "COST_SETTINGS": {
        "data_processer_python": r"C:\Users\User\Desktop\ada-chem\data_processing\venv\Scripts\python.exe",
        "data_processer_script": r"C:\Users\User\Desktop\ada-chem\data_processing\venv\Lib\site-packages\data_processing\zippleback\get_cost.py",
    },
    "DATABASE_DATA": {
        'zippleback': {
            'sensor': ['***-pressure-slide_handler.csv', '***-pressure-spin_coater.csv'],
            'spectroscopy': ['***-uvvis-_r-pos_*.csv', '***-uvvis-_t-pos_*.csv', '***-uvvis-blank_r-pos_*.csv',
                             '***-uvvis-blank_t-pos_*.csv',
                             '***-uvvis-_r-pos_*.json', '***-uvvis-_t-pos_*.json', '***-uvvis-blank_r-pos_*.json',
                             '***-uvvis-blank_t-pos_*.json'],
            'conductivity': ['***-conductivity-pos_*.csv'],
            'images': ['***-flir_image-pos_*.jpg', '***-flir_image-pos_*.json'],
            'generic': ['sample_aggregate.csv', 'aggregate_pseudomobility.csv', 'sample_parameters.json'],
            'position_identifier': ['pos_']
        }
    },
    "ROBOT_PARAMS": {},  # to be filled later
    "DISPENSING": {
        "DATA_PATH": r"C:\Users\User\Desktop\ada-chem\zippleback\support_tools\dispense_accuracy.json"
    },
    "MONGODB": {
        "username": 'ada_admin',
        "password": 'Unicorn112!',
        "database_name": 'ada_database',
        "collection_name": 'ada',
    },
    "MIX_CHEMICALS": {
        "CAPPED_MIX_VIALS": False,
        "WEIGH": True,
        "SAFE_VOLUME": 1.6,  # the volume that is safe to withdraw from a 2 mL vial
        "INITIAL_PROMPT": False,
    },
    "CONTROLLER": {
        "no_sleep": True,
        "partial_sleep": True,  # This is to not sleep movements but sleep other calls for use with simulator
        "verbose": False,
        "log": False,
    },
    "ITERATIONS": {
        "MAX": 1000,  # Maximum before exit
        "ENUMERATION_STARTING_VALUE": 0,
    },
    "FLIR_CAMERA": {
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
    },
    "VIDEO": {
        "PASSWORD": "unicorn112"
    },
    "SPIN_COAT": {
        "SPEED": {  # RPM
            "VALUE": 1000,
        },
        "TIME": {  # Seconds
            "VALUE": 60,
        },
        'DISPENSE_VOLUME': {
            'UNITS': 'mL',
            'VALUE': 0.1},

    },
    "SPECTROMETRY": {
        "BLANK_SLIDE_NUM": 0,  # Do not change in normal run operation
        "SCANS_TO_AVERAGE": 10,
        "REFLECTION_REFERENCE": '20191128_DRLI_aluminum_reflection_standard_50_nm.csv',
        "REF_SLIDE_POS": 79,
        "OFFSETS": [float(a) for a in range(7)],
        "SATURATION_WAVELENGTH": 550,
        "WARMUP_TIME": 0,  # time (s) to allow stellarnet to warm up set to 0 by default which assumes the lamps are already warmed up - TODO automate warmup sequence
    },
    "CONDUCTIVITY": {
        "KEITHLEY_SETTINGS": {
            "script_name": r'20190920_updated_voltage_sweep',
            "settling_delay": 3,
            "v_start": 0,
            "v_end": 1,
            "v_step": 0.2,
            "nplc": 10,
        },
    },
    "ANNEALING": {
        "TIME": {
            "VALUE": 0
        }
    },
    "ARDUINO": {
        "COM_PORT": "COM14",
    },
    "SPEED_MANAGER": {
        "SAFE_MODE": False,
        "SAFE": {
            'top_speeds': {
                "slide": 5000,
                "pipette": 5000,
                "lid": 5000,
                "handler": 5000,
                'cover': 5000,
                'vial': 5000,
            },
            'slow_speed': 5000,
            'fast_speed': 5000,
            'top_accels': {
                "slide": 50000,
                "pipette": 50000,
                "lid": 50000,
                "handler": 50000,
                'cover': 50000,
                'vial': 50000,
            },
            'slow_accel': 50000,
            'fast_accel': 50000,
            'verbose': True,
        },
        "NORMAL": {
            'top_speeds': {
                "slide": 40000,
                "pipette": 30000,
                "lid": 40000,
                "handler": 40000,
                'cover': 40000,
                'vial': 30000,
            },
            'slow_speed': 5000,
            'fast_speed': 45000,
            'top_accels': {
                "slide": 80000,
                "pipette": 60000,
                "lid": 80000,
                "handler": 80000,
                'cover': 80000,
                'vial': 60000,
            },
            'slow_accel': 50000,
            'fast_accel': 100000,
            'verbose': True,
        },
    },
    "PATHS": {
        "BASE_PATH": _BASE_PATH,  # old DATA_PATH
        "CAMPAIGN_NAME": _CAMPAIGN_NAME,  # also old EXECUTION_FOLDER
        "FOLDER_PATH": _FOLDER_PATH,  # old EXECUTION_FOLDER_LOCATION
        "VIDEO_PATH": r'D:\zb-data-video',  # old VIDEO_FOLDER_LOCATION
        "ROBOT_SCRIPT_PATH": os.path.join(_HOME, "Desktop/ada-chem/zippleback"),
        "DATA_PROCESSOR_FOLDER": '_data_processor_output'
    },
    "DATE_FORMAT": "%Y-%m-%d_%H-%M-%S",
    "SAMPLE_FOLDER_STRUCT": ['UVVIS', 'IMAGES', 'CONDUCTIVITY', 'SENSOR'],
    "GOOGLE_DRIVE": {
        "ZB_DATA_DRIVE_FOLDER_ID": "1Vtpghb3lP1k_KyoXekVWZ2oiXqdJZp1e"
    },
    "LOGGING": {
            "DICT_CONFIG": {
                'version': 1,
                'disable_existing_loggers': False,
                'formatters': {
                    'colored_console': {
                        '()': 'coloredlogs.ColoredFormatter',
                        'format': "%(asctime)s: [%(threadName)s] %(name)s:  %(levelname)s: %(message)s",
                        'level_styles': {
                            'critical': {'color': 'red', 'bold': True},
                            'debug': {'color': 'white'},
                            'error': {'color': 'red'},
                            'info': {'color': 'cyan'},
                            'warning': {'color': 'yellow'}
                        },
                        'field_styles': {
                            'asctime': {'color': 'white'},
                            'hostname': {'color': 'magenta'},
                            'threadName': {'color': 'magenta'},
                            'levelname': {'color': 'black', 'bold': True},
                            'name': {'color': 'blue'},
                            'programname': {'color': 'cyan'}
                        }

                    },
                    'default': {
                        'format': "%(asctime)s: [%(threadName)s] %(name)s:  %(levelname)s: %(message)s",
                    }
                },
                'filters': {
                    'console_filter': {
                        '()': ConsoleFilter,
                        'param': [
                            # filters for log messages first part is
                            ('name', 'north'),
                            ('msg', 'thread 1'),
                        ],
                    }
                },
                'handlers': {
                    'console': {
                        'class': 'logging.StreamHandler',
                        'level': "DEBUG",
                        'formatter': 'colored_console',
                        'filters': ['console_filter']
                    },
                    'file': {
                        'class': 'logging.FileHandler',
                        'filename': os.path.join(_FOLDER_PATH, "campaign_log.log"),
                        'formatter': 'default',
                        'level': "DEBUG",
                        'mode': 'w',
                        'encoding': 'utf-8',
                    },
                },
                'root': {
                    'level': "DEBUG",
                    'handlers': ['console', 'file']
                },
            }
        },
    "fmfn": {
        'continue_optimization': control_config['CAMPAIGN']['CONTINUE_CAMPAIGN'],
        'path_to_prior': '',
        'campaign_folder': _FOLDER_PATH,
    },
    "List": {
        "param_list": {},
        "transform": True
    },
    "Random": {
    },
    "Phoenics": {
        "number_of_iterations": 1000,
        "batch_size": 2,  # controls the explore/exploit behaviour
        "optimisation_type": "maximize",  # controls the explore/exploit behaviour
        "campaign_folder": _FOLDER_PATH,
        'continue_optimization': control_config['CAMPAIGN']['CONTINUE_CAMPAIGN'],
        'path_to_prior': r'',
        'print_progress_bar': False,
        'lambda_bounds': [-1, 1]
    }
}


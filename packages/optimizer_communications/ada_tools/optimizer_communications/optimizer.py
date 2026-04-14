import logging
from opt_suite.optimizers import get_optimizer
import os
import numpy as np

logger = logging.getLogger(__name__)


example_opt_params_new = [
    {
        "name": "List",
        "number_of_runs": 2,
        "settings": {
            "list_points": {
                'acac_amount': [1, 2],
                'anneal_temperature': [1, 2],
                'fuel_oxidizer_ratio': [1, 2],
                'concentration': [1, 2],
            },
        }
    },
    {
        "name": "Sobol",
        "number_of_runs": 5,
        "settings": {
        }
    },
    {
        "name": "EHVI",
        "number_of_runs": 0,
        "settings": {
            "rel_noise": {"conductivity_avg": 0.15, "concentration": 0},
        }
    }
]


class Optimizer:
    def __init__(self):
        self.optimizer = None

    def setup_optimizer(self, config, parameters):
        # get the objectives
        objectives = []
        if "DATA_PROCESSOR" in config["CAMPAIGN"]:
            _obj = config["CAMPAIGN"]["DATA_PROCESSOR"]["OBJECTIVE"]
            # check number of objectives
            if not isinstance(_obj, list):
                _obj = [_obj]

            for o in _obj:
                # legacy
                if isinstance(o, str):
                    o = {'name': o}
                objectives.append(o)
                logging.info(f"MAIN: adding objective: {o}")
            logging.info(f"MAIN: number of objectives: {len(objectives)}")
        else:  # need some objectives to keep the optimizer happy
            objectives = [
                {
                    "name": "anneal_temperature",
                    "reference_point": 1e-9,
                    "minimize": False,
                    "dynamic": "5% of max"
                },
                {
                    "name": "anneal_temperatureb",
                    "reference_point": 1e-9,
                    "minimize": False,
                    "dynamic": "5% of max"
                },
            ]

        # SET UP OPTIMIZER AND TRANSFORMER ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
        if 'OPTIMIZER' not in config['CAMPAIGN']:
            logger.warning("MAIN: optimizer not provided, defaulting to random search")
            selected_optimizer = "Random"
            self.optimizer = get_optimizer(selected_optimizer)()
        else:
            child = None
            child_runs = 0
            selected_optimizer = None
            optimizer_settings = None
            # create hierarchy in reverse
            for opt_id, opt in enumerate(config["CAMPAIGN"]["OPTIMIZER"]):
                selected_optimizer = opt["name"]
                optimizer_settings = opt["settings"]

                default_settings = config.get(selected_optimizer, {})  # get any default settings
                opt_all =  config.get("Opt_all", {})
                optimizer_settings = {**opt_all, **default_settings, **optimizer_settings}  # override defaults

                # if we are continuing a campaign
                # if selected_optimizer != "Botorch":
                optimizer_settings['path_to_prior'] = config['CAMPAIGN'].get('CONTINUE_CAMPAIGN', "")
                optimizer_settings['iteration'] = config['iteration_count']
                # optimizer_settings['path_to_prior'] = ""  # TODO test path to prior

                # initialise optimiser
                child = get_optimizer(selected_optimizer)(opt_id=opt_id, child=child, child_runs=child_runs, **optimizer_settings)
                child_runs += opt["number_of_runs"]  # for next optimizer

            # selected_optimizer is now the last optimizer instantiated - this is the main optimizer
            self.optimizer = child

            for o in objectives:
                self.optimizer.add_objective(**o)

            if optimizer_settings['path_to_prior'] != "":  # a path was provided
                # check the path exists
                if not os.path.exists(optimizer_settings['path_to_prior']):
                    raise ValueError(f"CONTINUE_CAMPAIGN must be valid path to previous campaign or empty: {config['CAMPAIGN'].get('CONTINUE_CAMPAIGN', '')} ")
            else:
                # add the parameters only if we are not continuing
                for param, vals in parameters.items():
                    self.optimizer.add_parameter(name=param, pmax=vals['maximum'], pmin=vals['minimum'])
        return selected_optimizer, objectives

    def request_params(self):
        return_value = self.optimizer.request_parameters(return_meta=True)
        optimizer_parameters = return_value[0]
        param_type = return_value[1]
        if len(return_value) > 2:
            beta_value = return_value[2]
        else:
            beta_value = np.nan
        logger.info(f"returning parameters {optimizer_parameters} of type {param_type}")
        return optimizer_parameters, param_type, beta_value

    def return_result(self, realizaed_parameters, result):
        self.optimizer.set_xy(np.array([realizaed_parameters]), np.array([result]))
        return 0

    def save(self, file_path, file_name):
        self.optimizer.save(file_path, file_name)

    def ignore(self, point_to_ignore):
        self.optimizer.ignore(point_to_ignore)

    def unignore(self, point_to_unignore):
        self.optimizer.unignore(point_to_unignore)

    def stop_worker(self):
        self.optimizer.opt._stop_worker()


if __name__ == '__main__':
    opt = Optimizer()
    config = {
        "CAMPAIGN": {
            "NAME": "combustion_synthesis_30072020",
            "OWNER": "BenM",
            "OPTIMIZER": {
                "EHVI": {
                    "points_to_test": {
                        'acac_amount': [0],
                        'anneal_temperature': [0],
                        'fuel_oxidizer_ratio': [0],
                        'concentration': [0],
                    },
                    "rel_noise": {"condxrfman_avg": 0.2, "anneal_temperature": 0},
                    "sobol_iters": 0,
                    "ignore_points": [],
                },
            },
            "DATA_PROCESSOR": {
                "OBJECTIVE": [
                    {
                        "name": "condxrfman_avg",
                        "reference_point": 1e-9,
                        "minimize": False,
                        "dynamic": "5% of max"
                    },
                    {
                        "name": "anneal_temperature",
                        "reference_point": 280,
                        "minimize": True,
                    },
                ],
                "RESPONSE": "linear",
            },
            "CONTINUE_CAMPAIGN": r"C:\Users\User\zb-data\2021-01-12_16-26-56",
        },
    }
    opt.setup_optimizer(config=config,parameters=None)
    param = opt.request_parameters()
    print(param)

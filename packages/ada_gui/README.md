# Ada GUI

A GUI for generating configuration files for ada robots.

To install:
```
pip install "git+https://gitlab.com/ada-chem/ada_tools.git#egg=ada_tools.ada_gui&subdirectory=packages/ada_gui"
```

## Zippleback Interface
Zippleback requires 2 dictionaries and 2 functions that convert between the dictionaries to run an experiment.
1. Robot Parameters
    1. all variables that will be controlled by the optimiser;
    2. all robot parameters that will be altered from default (spin speed, spin time etc.);
    3. all solutions that will be dispensed by the robot.
    
```python
ROBOT_PARAMS = {
    "htm": {
        'stock_tray_name': 'stock_tray',    # <--- used by dispense routine
        'index': [0],                       # <--- used by dispense routine
        'chemical_name': 'Spiro(MePh)',
        'concentration': {'value': 40,
                          'units': 'mg/ml'},
        'molar_weight': {'value': 1225.43,
                         'units': 'mg'},
        'solvent': 'MeCN:2MePh',
        'density': {'value': 0.8508,        # <--- used by dispense routine
                    'units': 'g/cm^3'}
    },
    "tcnq": ...,
    "co": ...,
    "tbp": ...,
    "annealing_time": {
        "min": 0.,                          # <--- used in transformations
        "max": 240.,                        # <--- used in transformations
        "units": "s",
    }
}
```
2. Optimiser Parameters
    1. all parameters that will be passed and returned to the optimiser.
```python
OPTIMIZER_PARAMS = {
    'x0': {
        'display_name': 'HTM / Dopant',
        'minimum': 0.,
        'maximum': 1,
    },
    'x1': {
        'display_name': 'Co / TCNQ',
        'minimum': 0,
        'maximum': 1,
    },
    'x2': {
        'display_name': 'Annealing (s)',
        'minimum': 0.,
        'maximum': 1.,
    },
}
```
3. Forward Transformations
    1. This is a function that takes the `OPTIMIZER_PARAMS` as inputs and returns the values (for each key) in the `ROBOT_PARAMS` dictionary. 
    It must include all values even if they are not controlled by the optimiser.
```python
def forward_transformations(x0, x1, x2):
    # relative mols
    rel_mol_htm = 1
    rel_mol_tcnq = x0
    rel_mol_co = (x1 / (1054.71 / (1334.86 - 276.15))) * rel_mol_tcnq
    
    # relative volumes
    rel_vol_htm = rel_mol_htm * 1225.43
    rel_vol_co = rel_mol_co * 1054.71
    rel_vol_tcnq = rel_mol_tcnq * 276.15
    
    # 0.05% by mass/volume
    rel_vol_tbp = 0.05 * (rel_vol_htm + rel_vol_co + rel_vol_tcnq)
    
    total_rel_vol = rel_vol_htm + rel_vol_co + rel_vol_tcnq + rel_vol_tbp
    
    max_volume = 0.250
    
    # keys must match ROBOT_PARAMS
    return {
        'htm': (rel_vol_htm / total_rel_vol) * max_volume,
        'co': (rel_vol_co / total_rel_vol) * max_volume,
        'tcnq': (rel_vol_tcnq / total_rel_vol) * max_volume,
        'tbp': (rel_vol_tbp / total_rel_vol) * max_volume,
        'annealing_time': x2 * 240,
    }
```

4. Reverse Transformations
    1. This function takes the actual realised values (may be different that requested) of the `ROBOT_PARAMS` and the requested `OPTIMIZER_PARAMS`
    as inputs and returns the realised values for the `OPTIMIZER_PARAMS`.

```python
def reverse_transformations(htm, co, tcnq, tbp, annealing_time, x0, x1, x2):
    # absolute mols
    mol_htm = htm / 1225.43
    mol_co = co / 1054.71
    mol_tcnq = tcnq / 276.15
    
    # x0 and x1
    dopant_ratio = mol_tcnq / mol_htm
    co_ratio = (mol_co / mol_tcnq) * (1054.71 / (1334.86 - 276.15))
    
    # for degenerate points
    if dopant_ratio == 0:
        co_ratio = x1
    
    # keys must match OPTIMISER_PARAMS
    return {
        'x0': dopant_ratio,
        'x1': co_ratio,
        'x2': annealing_time / 240,
    }
```
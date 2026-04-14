# Annealing Oven

## Installation
For communicating with the V2 custom annealing oven using the north-robotics dev board and an OmegaCN7500 temperature controller.

To install:
```
pip install "git+https://gitlab.com/ada-chem/ada_tools.git#egg=ada_tools.annealing_oven&subdirectory=packages/annealing_oven"
```

## OmegaCN7500

To factory reset the OmegaCN7500, follow these instructions:

1. Press the INDEX KEY while at the Home Display until the controller reads LoC in the process display.  
Use the UP arrow to select LoC1.  
Press the ENTER KEY to save this value.
   
2. Press and hold the UP and DOWN arrows simultaneously for one second.  
Upon releasing the buttons, the display will read SHou in the PV display and oFF in the SV display.

3. Press the INDEX key once and the controller will read PASS in the PV display and a 4321 in the SV display.  
Adjust the value in the SV display to 1357 using the UP and DOWN arrows.  
Press the ENTER KEY to save the value.

4. Cycle the power on the controller.  
Upon power up, all of the user set values have been erased.


These instructions can also be found on page 28 of the [manual](https://assets.omega.com/manuals/M4437.pdf#page=29).

<br>
To set up the OmegaCN7500 settings for the first time, or after a factory reset, follow these instructions:

1. Press the ENTER KEY at the Home Display and hold for 3 seconds to enter Initial Setting Menu.

2. Set inPt : Thermocouple type. Zippleback's oven uses type K, which in the settings looks like a mirrored y.

3. Skip past default values/ programatically set values:
   + tPUn: Temperature units;  
   + tP-H: Temperature range upper limit;  
   + tP-L: Temperature range lower limit;
   + CtrL: Control mode;
   + PAtn: Ramp/Soak Pattern Selection;
4. Set S-HC: Heat/Cool Selection. The Omega has Outputs (1, 2), and possible settings are:
   + HEAt: (Heating, None)
   + CooL: (Cooling, None)
   + H1C2L: (Heating, Cooling)
   + H2C1: (Cooling, Heating)
5. Skip alarms: ALA1, ALA2, ALA3, SALA.
6. Set CoSH: Allow remote communications (on).
7. Set C-SL: Set communications to use RTU.
8. Set C-no: Set controller address, making sure that this is set to the same as that used in OmegaCN7500's initialziation call.
9. Set LEn: Set communication data length to 8 bits. (Default by minimalmodbus)
10. Set PrtY: Set communication parity bit to nonE. (Default by minimalmodbus)
11. Set StoP: Set communication stop bit to 1. (Default by minimalmodbus)

These settings can also be found on pages 20-22 of the [manual](https://assets.omega.com/manuals/M4437.pdf#page=21).

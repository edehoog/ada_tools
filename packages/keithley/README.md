# Keithley

Generic library for communicating with Keithley power supplies using VISA. Tested on Keithley 2260B and a Keithley 2231A.

Supports basic channel voltage/current settings and reading from channels:

Usage:
```python
from ada_tools.keithley import keithley

# connect to instrument
k2260b = keithley.PSU(port_name="ASRL5::INSTR")

# set to 5V 1 A
k2260b.set_voltage(3.5, channel=0)
k2260b.set_current(1, channel=0)

# set output state to on
k2260b.on()

# set output state to off
k2260b.off()

while True:
    i = input("press any key to toggle output, 'exit' to disconnect \n")
    if i == 'exit':
        break

    # toggle output state
    k2260b.toggle(delay=0.5)

    # get the current and voltage readings
    print(f"Voltage: {k2260b.get_voltage(channel=0)} V, Current: {k2260b.get_current(channel=0)} A \n")

# disconnect from instrument
k2260b.disconnect()
```

To install:
```
pip install "git+https://gitlab.com/ada-chem/ada_tools.git#egg=ada_tools.keithley&subdirectory=packages/keithley"
```
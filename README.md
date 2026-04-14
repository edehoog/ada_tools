# Ada Tools

A collection of useful tools common for Ada projects. All packages in this repo will be installed under `ada_tools`, i.e. `ada_tools.stellarnet`.

## Packages
* Stellarnet - communicating with Stellarnet spectrometers and light sources using a custom Raspberry Pi + Arduino setup.
```
pip install "git+https://gitlab.com/ada-chem/ada_tools.git#egg=ada_tools.stellarnet&subdirectory=packages/stellarnet"
```
* Slack - wrapper around the Slack API for communicating within the ada-chem Slack group.
```
pip install "git+https://gitlab.com/ada-chem/ada_tools.git#egg=ada_tools.slack&subdirectory=packages/slack"
```
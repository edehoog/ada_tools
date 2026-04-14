from setuptools import setup, find_packages

# TODO: change this to reflect the gantry station install.

PACKAGE = 'gantry_station'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [
    "ada_tools.tcpip_template @ git+https://gitlab.com/ada-chem/ada_tools.git@master#egg=ada_tools.tcpip_template&subdirectory=packages/tcpip_template",
    "src.gantry_station @ git+https://gitlab.com/ada-chem/gantry_station.git@master#egg=src.gantry_station"
]

EXTRA_REQUIRES = {
}
packages = [NAME]
# package_list = [
#                 "central_controller",
#                 "contact_angle_controller",
#                 "dmm_controller",
#                 "gantry_controller",
#                 "gui_files",
#                 "images",
#                 "master_station_controller",
#                 "motor_controller",
#                 "probe_station_controller",
#                 "switch_matrix_controller",
#                 "tools",
#                 "zeiss_control",
#                 ]
#
# for package in package_list:
#     packages.append(f'ada_tools.{PACKAGE}.{package}')

setup(
    name=NAME,
    # version=about["__version__"],
    install_requires=INSTALL_REQUIRES,
    extra_requires=EXTRA_REQUIRES,
    # namespace_packages=['ada_tools'],
    # packages=[NAME] + find_packages(),
    packages=packages,
    package_data={},
    zip_safe=False,
)

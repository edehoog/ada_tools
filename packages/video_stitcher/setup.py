from setuptools import setup, find_packages

PACKAGE = 'video_stitcher'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

# INSTALL_REQUIRES = ['obs-websocket-py',
#                     "ada_toolbox @ git+https://gitlab.com/ada-chem/toolbox.git@master#egg=ada_toolbox",
#                     "ada_tools.tcpip_template @ git+https://gitlab.com/ada-chem/ada_tools.git@master#egg=ada_tools.tcpip_template&subdirectory=packages/tcpip_template"
#                     ]
INSTALL_REQUIRES = []

EXTRA_REQUIRES = {
}
packages = [NAME]


setup(
    name=NAME,
    install_requires=INSTALL_REQUIRES,
    extra_requires=EXTRA_REQUIRES,
    packages=packages,
    package_data={},
    zip_safe=False,
)

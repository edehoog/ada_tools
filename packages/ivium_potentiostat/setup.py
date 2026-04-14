from setuptools import setup

PACKAGE = 'ivium_potentiostat'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [ "ada_tools.tcpip_template @ git+https://gitlab.com/ada-chem/ada_tools.git@master#egg=ada_tools.tcpip_template&subdirectory=packages/tcpip_template"
                   ]

setup(
    name=NAME,
    version=about["__version__"],
    install_requires=INSTALL_REQUIRES,
    namespace_packages=['ada_tools'],
    packages=[NAME],
    package_data={'': ['IVIUM_remdriver.dll', 'IVIUM_remdriver.h']},
    zip_safe=False,
)

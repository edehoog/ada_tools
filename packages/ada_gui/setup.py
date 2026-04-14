from setuptools import setup, find_packages

PACKAGE = 'ada_gui'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [
    'pyqt5-tools', 'matplotlib'
]

setup(
    name=NAME,
    version=about["__version__"],
    install_requires=INSTALL_REQUIRES,
    namespace_packages=['ada_tools'],
    packages=[NAME, f'{NAME}/promotions', f'{NAME}/toolbox'],
    package_data={'': ['resources/*.*']},
    zip_safe=False,
)

from setuptools import setup

PACKAGE = 'annealing_oven'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [
    "minimalmodbus",
    "north_c9==0.3.1",
    "pandas",
    "numpy",
    "simple_pid"
]

EXTRA_REQUIRES = {
    "plot": ["dash", "plotly"],
}

setup(
    name=NAME,
    version=about["__version__"],
    install_requires=INSTALL_REQUIRES,
    extra_requires=EXTRA_REQUIRES,
    namespace_packages=['ada_tools'],
    packages=[NAME],
    zip_safe=False,
)

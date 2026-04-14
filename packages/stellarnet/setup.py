from setuptools import setup

PACKAGE = 'stellarnet'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [
    'scipy',
    'pandas',
    'numpy',
    'requests',
    'matplotlib',
    'ada_core @ git+https://gitlab.com/ada-chem/ada_core.git@zippleback#egg=ada_core',
]

setup(
    name=NAME,
    version=about["__version__"],
    install_requires=INSTALL_REQUIRES,
    namespace_packages=['ada_tools'],
    packages=[NAME],
    package_data={'': ['reflection_references/*.csv']},
    zip_safe=False,
)

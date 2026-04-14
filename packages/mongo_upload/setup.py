from setuptools import setup

PACKAGE = 'mongo_upload'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [
    'ada_database @ git+https://gitlab.com/ada-chem/ada_database.git@master#egg=ada_database'
]

setup(
    name=NAME,
    version=about["__version__"],
    install_requires=INSTALL_REQUIRES,
    namespace_packages=['ada_tools'],
    packages=[NAME],
    package_data={},
    zip_safe=False,
)

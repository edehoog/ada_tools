from setuptools import setup

PACKAGE = 'optimizer_communications'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [
]

EXTRA_REQUIRES = {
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

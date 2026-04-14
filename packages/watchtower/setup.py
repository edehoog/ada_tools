from setuptools import setup, find_packages

PACKAGE = 'watchtower'
NAME = f'ada_tools.{PACKAGE}'

about = {}
with open(f'ada_tools/{PACKAGE}/__about__.py') as fp:
    exec(fp.read(), about)

with open("README.md", "r") as fh:
    DESCRIPTION = fh.read()

INSTALL_REQUIRES = [
    "ada_tools.tcpip_template @ git+https://gitlab.com/ada-chem/ada_tools.git@master#egg=ada_tools.tcpip_template&subdirectory=packages/tcpip_template",
    "src.watchtower @ git+https://gitlab.com/ada-chem/watchtower.git@main#egg=src.watchtower"
]

EXTRA_REQUIRES = {
}
packages = [NAME]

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

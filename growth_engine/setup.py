from setuptools import setup, find_packages

with open("requirements.txt") as f:
    install_requires = f.read().strip().split("\n")

setup(
    name="growth_engine",
    version="0.1.0",
    description="Justyol Growth Engine - Automated Ad Analytics & Scaling",
    author="Justyol Group",
    author_email="admin@justyol.com",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=install_requires,
)

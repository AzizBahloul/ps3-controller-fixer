"""Setup script for PS3 Controller Fixer."""
from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / 'README.md'
long_description = readme_file.read_text() if readme_file.exists() else ''

setup(
    name='ps3-controller-fixer',
    version='0.1.0',
    description='Debian desktop utility to diagnose and repair wireless pairing problems with PS3 controllers',
    long_description=long_description,
    long_description_content_type='text/markdown',
    author='Mohamed Aziz Bahloul',
    author_email='azizbahloul5@gmail.com',
    url='https://github.com/AzizBahloul/ps3-controller-fixer',
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        'PyQt6>=6.4.0',
        'google-generativeai>=0.3.0',
    ],
    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-qt>=4.2.0',
        ]
    },
    entry_points={
        'console_scripts': [
            'ps3-fixer=src.main:main',
        ],
    },
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: End Users/Desktop',
        'Topic :: System :: Hardware',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Operating System :: POSIX :: Linux',
    ],
    python_requires='>=3.8',
    package_data={
        'resources': ['*.qss', 'icons/*'],
    },
)

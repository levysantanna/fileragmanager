#!/usr/bin/env python3
"""
Setup script for FileRAGManager
"""

from setuptools import setup, Extension, find_packages
from setuptools.command.build_ext import build_ext
import numpy as np
import os
import sys

# C extension for filesystem operations
fs_extension = Extension(
    'fileragmanager.fs_engine._fs_ops',
    sources=[
        'fileragmanager/fs_engine/fs_ops.c',
        'fileragmanager/fs_engine/file_utils.c',
        'fileragmanager/fs_engine/metadata.c'
    ],
    include_dirs=[np.get_include()],
    libraries=['fuse', 'm'],
    extra_compile_args=['-O2', '-Wall', '-Wextra'],
    extra_link_args=['-lfuse', '-lm']
)

class BuildExt(build_ext):
    """Custom build extension to handle numpy dependencies"""
    def build_extension(self, ext):
        if ext.name == 'fileragmanager.fs_engine._fs_ops':
            ext.include_dirs.append(np.get_include())
        build_ext.build_extension(self, ext)

# Read README for long description
with open('README.md', 'r', encoding='utf-8') as fh:
    long_description = fh.read()

# Read requirements
with open('requirements.txt', 'r', encoding='utf-8') as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith('#')]

setup(
    name='fileragmanager',
    version='0.1.0',
    author='FileRAGManager Team',
    author_email='dev@fileragmanager.org',
    description='AI-powered file organization system',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/yourusername/fileragmanager',
    packages=find_packages(),
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: Developers',
        'Intended Audience :: End Users/Desktop',
        'License :: OSI Approved :: MIT License',
        'Operating System :: POSIX :: Linux',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: Desktop Environment :: File Manager',
        'Topic :: Scientific/Engineering :: Artificial Intelligence',
    ],
    python_requires='>=3.8',
    install_requires=requirements,
    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-qt>=4.2.0',
            'pytest-cov>=4.1.0',
            'black>=23.0.0',
            'flake8>=6.0.0',
            'mypy>=1.5.0',
        ],
    },
    ext_modules=[fs_extension],
    cmdclass={'build_ext': BuildExt},
    entry_points={
        'console_scripts': [
            'fileragmanager=fileragmanager.cli:main',
            'fragm=fileragmanager.cli:main',
        ],
        'gui_scripts': [
            'fileragmanager-gui=fileragmanager.gui:main',
        ],
    },
    include_package_data=True,
    package_data={
        'fileragmanager': [
            'resources/*',
            'config/*.yaml',
            'models/*.pkl',
        ],
    },
    zip_safe=False,
)

import os
import shutil

from setuptools import setup
from Cython.Build import cythonize
import numpy as np

setup(
    ext_modules=cythonize("build_graph.pyx", annotate=True),
    include_dirs=[np.get_include()]
)
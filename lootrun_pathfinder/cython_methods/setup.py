from setuptools import setup
from setuptools.extension import Extension
from Cython.Build import cythonize
import numpy as np

extensions = [
    Extension(
        name="build_graph",
        sources=["build_graph.pyx"],
        include_dirs=[np.get_include()],
        extra_compile_args=["/O2", "/GL", "/fp:fast", "/arch:AVX2"],
    )
]

setup(
    ext_modules=cythonize(extensions, annotate=True),
)
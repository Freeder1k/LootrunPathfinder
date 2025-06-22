from setuptools import setup
from setuptools.extension import Extension
from Cython.Build import cythonize
import numpy as np

extensions = [
    Extension(
        name="lootrun_pathfinder.cython_methods.build_graph",
        sources=["lootrun_pathfinder/cython_methods/build_graph.pyx"],
        include_dirs=[np.get_include()],
        extra_compile_args=["/O2", "/GL", "/fp:fast", "/arch:AVX2", "-O3", "-march=native"],
    ),
    Extension(
        name="lootrun_pathfinder.cython_methods.shortest_path",
        sources=["lootrun_pathfinder/cython_methods/shortest_path.pyx"],
        include_dirs=[np.get_include()],
        extra_compile_args=["/O2", "/GL", "/fp:fast", "/arch:AVX2", "-O3", "-march=native"],
        language="c++"
    )
]

setup(
    ext_modules=cythonize(extensions, annotate=True),
)
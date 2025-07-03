from setuptools import setup
from setuptools.extension import Extension
from Cython.Build import cythonize
import numpy as np

extensions = [
    Extension(
        name="lootrun_pathfinder.cython_methods.build_graph",
        sources=["lootrun_pathfinder/cython_methods/build_graph.pyx"],
        include_dirs=[np.get_include()],
    ),
    Extension(
        name="lootrun_pathfinder.cython_methods.shortest_path",
        sources=[
            "lootrun_pathfinder/cython_methods/shortest_path.pyx",
            "lootrun_pathfinder/cython_methods/CircularBucketQueue.cpp"
        ],
        include_dirs=[np.get_include()],
        language="c++",
    )
]

setup(
    ext_modules=cythonize(extensions, annotate=True),
)
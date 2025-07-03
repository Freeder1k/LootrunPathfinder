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
    # Extension(
    #     name="lootrun_pathfinder.cython_methods.bucket_queue",
    #     sources=["lootrun_pathfinder/cython_methods/CircularBucketQueue.cpp"],
    #     language="c++",
    # ),
    Extension(
        name="lootrun_pathfinder.cython_methods.shortest_path",
        sources=[
            "lootrun_pathfinder/cython_methods/shortest_path.pyx",
            "lootrun_pathfinder/cython_methods/CircularBucketQueue.cpp"
        ],
        include_dirs=[np.get_include()],
        language="c++",
        extra_compile_args=['/Zi', '/Od']
    )
]

setup(
    ext_modules=cythonize(extensions, annotate=True),
)
from setuptools import setup, find_packages

setup(
    name="bitcoin_evm_searcher",
    version="1.0.0",
    description="High-performance Bitcoin and EVM address search tool",
    author="Your Name",
    author_email="your.email@example.com",
    packages=find_packages(),
    install_requires=[
        "pyopencl",
        "numpy",
        "pycryptodome",
        "coincurve",
        "base58",
        "bech32",
        "tqdm",
        "psutil",
        "gpustat",
        "pycuda",
        "cupy-cuda11x",
        "cpuinfo"
    ],
    entry_points={
        'console_scripts': [
            'btc-searcher=main:main',
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
)
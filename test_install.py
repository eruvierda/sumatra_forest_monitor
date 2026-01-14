#!/usr/bin/env python3
"""
Installation Test Script
Run this to verify all dependencies are installed correctly
"""

import sys
import importlib

print("=" * 60)
print("Sumatra Forest Monitor - Installation Test")
print("=" * 60)
print()

# Test Python version
print(f"Python version: {sys.version}")
print(f"Python version info: {sys.version_info}")

if sys.version_info < (3, 12):
    print("WARNING: Python 3.12+ recommended")

print()

# Test results
passed = []
failed = []

# Essential packages
essential_packages = {
    "numpy": "Numerical computing",
    "scipy": "Scientific computing",
    "pandas": "Data analysis",
    "rasterio": "Geospatial raster I/O",
    "geopandas": "Geospatial data manipulation",
    "xarray": "Multi-dimensional arrays",
    "dask": "Parallel computing",
    "matplotlib": "Plotting",
    "folium": "Interactive maps",
}

# Optional packages
optional_packages = {
    "seaborn": "Statistical visualization",
    "plotly": "Interactive plots",
    "skimage": "Image processing",
    "sklearn": "Machine learning",
    "requests": "HTTP requests",
    "tqdm": "Progress bars",
    "click": "Command-line interface",
    "yaml": "YAML support",
}

print("Testing Essential Packages:")
print("-" * 40)

for package, description in essential_packages.items():
    try:
        mod = importlib.import_module(package)
        version = getattr(mod, "__version__", "unknown")
        print(f"[OK] {package:15} {description:40} ({version})")
        passed.append(package)
    except ImportError as e:
        print(f"[X] {package:15} {description:40} - MISSING")
        failed.append(package)

print()
print("Testing Optional Packages:")
print("-" * 40)

for package, description in optional_packages.items():
    try:
        mod = importlib.import_module(package)
        version = getattr(mod, "__version__", "unknown")
        print(f"[OK] {package:15} {description:40} ({version})")
    except ImportError:
        print(f"[ ] {package:15} {description:40} - Not installed")

print()
print("=" * 60)
print("SUMMARY")
print("=" * 60)
print(f"Essential packages: {len(passed)}/{len(essential_packages)} installed")

if len(failed) > 0:
    print()
    print("Missing essential packages:")
    for pkg in failed:
        print(f"  - {pkg}")
    print()
    print("To install missing packages:")
    print("  conda activate forest_monitor")
    print("  conda install -c conda-forge " + " ".join(failed))
    sys.exit(1)
else:
    print()
    print("[OK] All essential packages installed!")
    print()
    print("You can now run the project:")
    print("  python main.py --region riau --help")
    sys.exit(0)

# Test specific functionality
print()
print("Testing Functionality:")
print("-" * 40)

try:
    import numpy as np
    import rasterio
    from rasterio.transform import from_bounds

    # Test array operations
    arr = np.random.randn(100, 100)
    print("[OK] NumPy array operations")

    # Test rasterio
    transform = from_bounds(0, 0, 1, 1, 100, 100)
    print("[OK] Rasterio coordinate transforms")

    # Test geopandas
    import geopandas as gpd
    print("[OK] GeoPandas vector operations")

except Exception as e:
    print(f"[X] Functionality test failed: {e}")
    sys.exit(1)

print()
print("=" * 60)
print("All tests passed! Installation is complete.")
print("=" * 60)

# Installation Guide - Sumatra Forest Monitor

**Fixed installation instructions for Windows, macOS, and Linux**

---

## Quick Install (Recommended)

### For Windows Users

```bash
# Step 1: Install Miniconda (if not installed)
# Download from: https://docs.conda.io/en/latest/miniconda.html

# Step 2: Create environment
conda create -n forest_monitor python=3.10
conda activate forest_monitor

# Step 3: Install geospatial libraries via conda
conda install -c conda-forge gdal proj rasterio geopandas xarray dask scipy pandas

# Step 4: Install remaining packages via pip
pip install matplotlib seaborn folium plotly scikit-image scikit-learn
pip install requests tqdm click python-dateutil pyyaml python-dotenv

# Done!
python -c "import rasterio; print('Installation successful!')"
```

### For Linux/macOS Users

```bash
# Create conda environment
conda create -n forest_monitor python=3.10
conda activate forest_monitor

# Install all dependencies
conda install -c conda-forge gdal proj rasterio geopandas xarray dask
conda install -c conda-forge scipy pandas matplotlib seaborn
conda install -c conda-forge scikit-image scikit-learn folium

# Install Python utilities
pip install requests tqdm click python-dateutil pyyaml
```

---

## Alternative: Pip-Only Install

If you don't want to use conda:

```bash
# Create virtual environment
python -m venv forest_monitor
# Windows:
forest_monitor\Scripts\activate
# Linux/macOS:
source forest_monitor/bin/activate

# Install core packages
pip install numpy scipy pandas
pip install rasterio geopandas shapely fiona pyproj
pip install xarray dask netCDF4
pip install matplotlib seaborn folium plotly
pip install scikit-image scikit-learn
pip install requests tqdm click python-dateutil pyyaml python-dotenv
```

**Note:** If rasterio installation fails, install GDAL first:
- Windows: Use conda (recommended)
- Linux: `sudo apt-get install gdal-bin libgdal-dev`
- macOS: `brew install gdal`

---

## Troubleshooting Common Issues

### Issue 1: "Microsoft Visual C++ 14.0 is required"

**Solution:** Use conda instead of pip for geospatial packages

```bash
conda install -c conda-forge rasterio geopandas
```

### Issue 2: pyroSAR installation fails

**Solution:** pyroSAR has complex dependencies. You can:
1. Skip it and download data manually from ASF
2. Use the ASF data search interface instead

```bash
# Visit: https://search.asf.alaska.edu/
# Download Sentinel-1 GRD HV products manually
# Place in data/raw/<region_name>/
```

### Issue 3: GDAL/rasterio errors

**Solution:** GDAL must be installed before rasterio

```bash
# Via conda (recommended)
conda install -c conda-forge gdal rasterio

# Or set environment variables for pip install
# Windows: Download GDAL from GISInternals
```

### Issue 4: cartopy installation fails

**Solution:** cartopy is not required. The project uses folium for maps instead.

### Issue 5: earthengine-api not found

**Solution:** The package name is `earthengine-api` not `ee-api`

```bash
pip install earthengine-api
```

---

## Minimal Installation (For Testing)

If you just want to test the code without all dependencies:

```bash
# Create environment
conda create -n forest_monitor python=3.10
conda activate forest_monitor

# Install only essentials
conda install -c conda-forge gdal rasterio geopandas
pip install numpy scipy pandas matplotlib requests tqdm
```

---

## Verify Installation

```python
# Run this test
import sys
print("Python version:", sys.version)

# Test core imports
try:
    import numpy
    import scipy
    import pandas
    import rasterio
    import geopandas
    import xarray
    import matplotlib
    import folium
    print("All core packages installed!")
except ImportError as e:
    print(f"Missing: {e}")
```

---

## Downloading Data Without pyroSAR

If pyroSAR installation fails, use these alternatives:

### Option 1: ASF DAAC (Recommended)
1. Visit: https://search.asf.alaska.edu/
2. Select area on map
3. Filter: Sentinel-1, GRD, IW mode, HV polarization
4. Download and extract to `data/raw/<region_name>/`

### Option 2: Copernicus Data Space
1. Visit: https://dataspace.copernicus.eu/
2. Register (free)
3. Search and download Sentinel-1 SLC/GRD

### Option 3: Google Earth Engine
```python
import ee
ee.Initialize()

# Search and export data
s1 = ee.ImageCollection('COPERNICUS/S1_GRD') \
    .filterBounds(ee.Geometry.Rectangle([100, -1.5, 103, 0.5])) \
    .filterDate('2020-01-01', '2024-12-31')
```

---

## Updated Requirements File

Use `requirements_core.txt` instead of `requirements.txt`:

```bash
pip install -r requirements_core.txt
```

The core requirements file:
- Removes problematic packages (pyroSAR, cartopy, ee-plugins)
- Uses correct version numbers
- Separates optional dependencies

---

## Platform-Specific Notes

### Windows
- Use conda for geospatial packages
- GDAL/rasterio most problematic on Windows
- Consider Windows Subsystem for Linux (WSL)

### macOS
- May need Xcode command line tools
- `xcode-select --install`
- Homebrew recommended: `brew install gdal`

### Linux
- Install system packages first:
  ```bash
  sudo apt-get install gdal-bin libgdal-dev python3-gdal
  ```

---

## Docker Alternative (Advanced)

If all else fails, use Docker:

```bash
# Build container
docker build -t forest_monitor .

# Run
docker run -v $(pwd):/app forest_monitor
```

---

## Still Having Issues?

1. **Check Python version:** Must be 3.9 or higher
2. **Update pip:** `python -m pip install --upgrade pip`
3. **Use virtual environment:** Prevents system conflicts
4. **Install GDAL first:** Before rasterio/geopandas

---

## Summary: What You Actually Need

```
Essential (must have):
├── numpy, scipy, pandas
├── rasterio, geopandas
├── xarray, dask
├── matplotlib, folium
└── requests, tqdm

Optional (nice to have):
├── scikit-image
├── scikit-learn
├── seaborn, plotly
└── pyroSAR (or manual download)

Not needed:
├── cartopy (use folium instead)
├── sentinelhub (use free alternatives)
└── ee-plugins (doesn't exist)
```

---

Last updated: January 2025

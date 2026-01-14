# Installation Without Conda - Pip Only Guide

**For users who don't have Anaconda/Miniconda**

---

## Quick Start (Windows)

### Option 1: Automated Script (Easiest)

```bash
# Just double-click this file:
install_pip.bat
```

### Option 2: Manual Installation

```bash
# Step 1: Create virtual environment
python -m venv forest_monitor_env

# Step 2: Activate environment
forest_monitor_env\Scripts\activate.bat

# Step 3: Upgrade pip
python -m pip install --upgrade pip

# Step 4: Install GDAL (install this first!)
pip install GDAL==3.6.4

# Step 5: Install other packages
pip install numpy scipy pandas
pip install rasterio geopandas xarray dask
pip install matplotlib seaborn folium plotly
pip install scikit-image scikit-learn
pip install requests tqdm click python-dateutil pyyaml

# Step 6: Test
python test_install.py
```

---

## If GDAL Installation Fails

### Solution 1: Use Pre-built Wheels

```bash
# Download from Christoph Gohlke's repository
# Visit: https://www.lfd.uci.edu/~gohlke/pythonlibs/#gdal

# For Python 3.10 64-bit, download:
# GDAL-3.6.4-cp310-cp310-win_amd64.whl

# Then install:
pip install path\to\GDAL-3.6.4-cp310-cp310-win_amd64.whl
```

### Solution 2: Use OSGeo4W

```bash
# 1. Download OSGeo4W installer:
#    https://trac.osgeo.org/osgeo4w/

# 2. Install GDAL via OSGeo4W

# 3. Set environment variables:
set GDAL_DATA_DIR=C:\OSGeo4W\share\gdal
set GDAL_DRIVER_PATH=C:\OSGeo4W\bin

# 4. Then install Python packages
pip install rasterio geopandas
```

### Solution 3: Skip GDAL (Not Recommended)

You can run the project with limited functionality:

```bash
# Install only what works without GDAL
pip install numpy scipy pandas matplotlib
pip install folium requests tqdm click

# Note: Will need to download preprocessed data
# Cannot process raw SAR data
```

---

## Minimal Working Installation

If you just want to test the code:

```bash
# Create virtual environment
python -m venv forest_monitor_env
forest_monitor_env\Scripts\activate.bat

# Install bare minimum
pip install numpy pandas matplotlib folium requests
pip install scikit-learn
```

Then download preprocessed demo data from:
- https://search.asf.alaska.edu/ (ASF DAAC)
- Or use the included sample data (if any)

---

## Alternative: Use Google Colab

If local installation is too difficult:

```python
# Open Google Colab: https://colab.research.google.com/

# Run in notebook:
!pip install rasterio geopandas xarray dask
!pip install matplotlib seaborn folium
!pip install scikit-image scikit-learn

# Then upload your code and run
```

---

## Common Windows Error Messages

### "Microsoft Visual C++ 14.0 is required"

**Solution:** Install Visual Studio Build Tools
1. Download: https://visualstudio.microsoft.com/downloads/
2. Install "Build Tools for Visual Studio"
3. Retry installation

### "Could not find a version that satisfies the requirement GDAL"

**Solution:** Use specific version or pre-built wheel
```bash
pip install GDAL==3.6.4
```

### "ERROR: rasterio requires GDAL >= 3.1"

**Solution:** Install GDAL first, then rasterio
```bash
pip install GDAL==3.6.4
pip install rasterio
```

### "Failed building wheel for shapely"

**Solution:** Install binary version
```bash
pip install shapely --only-binary shapely
```

---

## Verify Your Installation

```bash
# Activate environment first
forest_monitor_env\Scripts\activate.bat

# Run test
python test_install.py

# You should see:
# ✓ numpy
# ✓ scipy
# ✓ pandas
# ✓ rasterio
# ✓ geopandas
# ✓ matplotlib
# ✓ folium
```

---

## Create a Desktop Shortcut

For easy access:

```batch
# Create a batch file: start_forest_monitor.bat
@echo off
cmd /k "cd /d D:\Documents\FIRDAUS\geo\dinsar\sumatra_forest_monitor && forest_monitor_env\Scripts\activate.bat"
```

Or create a Windows shortcut with target:
```
cmd /k "cd /d D:\FULL\PATH\TO\sumatra_forest_monitor && forest_monitor_env\Scripts\activate.bat"
```

---

## Next Steps After Installation

1. **Download Data Manually** (since pyroSAR is hard to install)

   Visit: https://search.asf.alaska.edu/

   - Draw your area of interest (e.g., Riau, Indonesia)
   - Filter: Sentinel-1, GRD, IW mode, HV polarization
   - Download a few scenes
   - Extract to: `data/raw/riau/`

2. **Run the Project**

   ```bash
   # Activate environment
   forest_monitor_env\Scripts\activate.bat

   # Process existing data
   python main.py --region riau --process-only --visualize-only
   ```

3. **Check Results**

   Results will be in `outputs/` folder:
   - `outputs/figures/` - PNG maps
   - `outputs/maps/` - Interactive HTML maps
   - `outputs/reports/` - Statistical reports

---

## Environment Variables (If Needed)

If rasterio can't find GDAL:

```batch
# Add to system environment or set temporarily:
set GDAL_DATA_DIR=C:\path\to\forest_monitor_env\Lib\site-packages\osgeo\data
set PROJ_LIB=C:\path\to\forest_monitor_env\Lib\site-packages\osgeo\data
```

---

## Still Having Issues?

### Use Docker (Last Resort)

```bash
# Install Docker Desktop
# Create Dockerfile:
FROM python:3.10
RUN apt-get update && apt-get install -y gdal-bin libgdal-dev
RUN pip install rasterio geopandas xarray dask matplotlib folium
WORKDIR /app
COPY . /app
CMD ["python", "main.py", "--help"]

# Build and run:
docker build -t forest_monitor .
docker run -v %cd%:/app forest_monitor python main.py --region riau
```

---

## Package Status

| Package | Status | Alternative |
|---------|--------|------------|
| numpy | ✓ Easy | - |
| scipy | ✓ Easy | - |
| pandas | ✓ Easy | - |
| rasterio | ⚠️ Needs GDAL | Use pre-built wheel |
| geopandas | ⚠️ Needs GDAL | Use pre-built wheel |
| matplotlib | ✓ Easy | - |
| folium | ✓ Easy | - |
| scikit-image | ✓ Easy | - |
| scikit-learn | ✓ Easy | - |
| pyroSAR | ✗ Difficult | Manual download |

---

Last updated: January 2025

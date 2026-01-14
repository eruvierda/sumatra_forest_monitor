#!/bin/bash
# Sumatra Forest Monitor - Installation Script for Linux/macOS

set -e  # Exit on error

echo "============================================================"
echo "   Sumatra Forest Monitor - Installation Script"
echo "============================================================"
echo ""

# Check if conda is installed
if ! command -v conda &> /dev/null; then
    echo "ERROR: conda not found!"
    echo "Please install Miniconda first:"
    echo "  https://docs.conda.io/en/latest/miniconda.html"
    exit 1
fi

echo "[1/5] Creating conda environment..."
conda create -n forest_monitor python=3.10 -y

echo ""
echo "[2/5] Activating environment..."
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate forest_monitor

echo ""
echo "[3/5] Installing geospatial libraries (this may take a while)..."
conda install -c conda-forge gdal proj rasterio geopandas xarray dask scipy pandas -y

echo ""
echo "[4/5] Installing visualization packages..."
pip install matplotlib seaborn folium plotly

echo ""
echo "[5/5] Installing additional utilities..."
pip install scikit-image scikit-learn requests tqdm click python-dateutil pyyaml python-dotenv

echo ""
echo "============================================================"
echo "   Installation Complete!"
echo "============================================================"
echo ""
echo "To activate the environment, run:"
echo "  conda activate forest_monitor"
echo ""
echo "To verify installation:"
echo "  python -c \"import rasterio; print('OK!')\""
echo ""
echo "To run the project:"
echo "  python main.py --region riau"
echo ""

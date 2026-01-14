@echo off
REM Sumatra Forest Monitor - Installation Script for Windows
REM This script installs all dependencies using conda

echo ============================================================
echo    Sumatra Forest Monitor - Installation Script
echo ============================================================
echo.

REM Check if conda is installed
where conda >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: conda not found!
    echo Please install Miniconda first:
    echo https://docs.conda.io/en/latest/miniconda.html
    pause
    exit /b 1
)

echo [1/5] Creating conda environment...
conda create -n forest_monitor python=3.10 -y
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to create environment
    pause
    exit /b 1
)

echo.
echo [2/5] Activating environment...
call conda activate forest_monitor

echo.
echo [3/5] Installing geospatial libraries (this may take a while)...
conda install -c conda-forge gdal proj rasterio geopandas xarray dask scipy pandas -y
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: Some packages may have failed
    echo Continuing with remaining packages...
)

echo.
echo [4/5] Installing visualization packages...
pip install matplotlib seaborn folium plotly

echo.
echo [5/5] Installing additional utilities...
pip install scikit-image scikit-learn requests tqdm click python-dateutil pyyaml python-dotenv

echo.
echo ============================================================
echo    Installation Complete!
echo ============================================================
echo.
echo To activate the environment, run:
echo     conda activate forest_monitor
echo.
echo To verify installation:
echo     python -c "import rasterio; print('OK!')"
echo.
echo To run the project:
echo     python main.py --region riau
echo.

pause

@echo off
REM Sumatra Forest Monitor - Installation Script WITHOUT Conda
REM For users who don't have conda/Anaconda installed

echo ============================================================
echo    Sumatra Forest Monitor - Installation (No Conda)
echo ============================================================
echo.

REM Check Python
python --version >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Python not found!
    echo Please install Python 3.9+ from:
    echo https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Python found. Checking version...
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYVER=%%i
echo Python %PYVER%
echo.

REM Create virtual environment
echo [1/4] Creating virtual environment...
python -m venv forest_monitor_env
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

REM Activate virtual environment
echo.
echo [2/4] Activating virtual environment...
call forest_monitor_env\Scripts\activate.bat

REM Upgrade pip
echo.
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install core packages
echo.
echo [3/4] Installing core packages...
echo This may take several minutes...
pip install numpy scipy pandas
pip install GDAL==3.6.4
pip install rasterio shapely fiona pyproj
pip install geopandas
pip install xarray dask netCDF4
pip install matplotlib seaborn folium plotly
pip install scikit-image scikit-learn
pip install requests tqdm click python-dateutil pyyaml

REM Test installation
echo.
echo [4/4] Testing installation...
python test_install.py

echo.
echo ============================================================
echo    Installation Complete!
echo ============================================================
echo.
echo IMPORTANT: To use the project, you must first activate the environment:
echo.
echo   forest_monitor_env\Scripts\activate.bat
echo.
echo Then run:
echo   python main.py --region riau
echo.
echo OR create a shortcut with this command:
echo   cmd /k "cd /d %CD% && forest_monitor_env\Scripts\activate.bat"
echo.

pause

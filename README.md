# Sumatra Forest Monitoring - SAR Deforestation Detection

**Project:** Detect and monitor deforestation in Sumatra, Indonesia using Sentinel-1 SAR data

**Location:** Sumatra, Indonesia
**Primary Data:** Sentinel-1 C-band SAR (Free)
**Tools:** Python, pyroSAR, Google Earth Engine, Custom algorithms

---

## Project Overview

This project uses Synthetic Aperture Radar (SAR) satellite imagery to detect and monitor deforestation in Sumatra, Indonesia. The all-weather capability of SAR makes it ideal for tropical regions where persistent cloud cover limits optical satellite monitoring.

### Why SAR for Sumatra?

- **All-weather imaging** - Penetrates clouds and rain
- **Day/night operation** - Independent of sunlight
- **Sensitivity to structure** - Detects forest disturbance
- **Regular coverage** - Sentinel-1 provides 6-12 day revisits
- **Free data** - No cost barrier for continuous monitoring

### Project Area

**Sumatra, Indonesia**
- Coordinates: [95°E - 106°E, 5°N - 6°S]
- Size: ~473,000 km²
- Key forests:
  - Leuser Ecosystem (Aceh)
  - Kerinci Seblat National Park
  - Bukit Barisan Selatan National Park
  - Tesso Nilo (Riau)

---

## Project Structure

```
sumatra_forest_monitor/
├── README.md                      # This file
├── requirements.txt               # Python dependencies
├── config.py                      # Configuration settings
├── main.py                        # Main processing script
├── data/
│   ├── raw/                       # Downloaded Sentinel-1 data
│   ├── processed/                 # Processed intermediate files
│   └── results/                   # Final deforestation maps
├── src/
│   ├── __init__.py
│   ├── data_acquisition.py        # Download Sentinel-1 data
│   ├── preprocessing.py           # SAR preprocessing
│   ├── forest_detection.py        # Forest cover detection
│   ├── change_detection.py        # Deforestation detection
│   ├── visualization.py           # Plotting and maps
│   └── utils.py                   # Utility functions
├── notebooks/
│   └── exploration.ipynb          # Jupyter notebook for testing
├── outputs/
│   ├── figures/                   # Generated plots
│   ├── maps/                      # GeoJSON/KMZ outputs
│   └── reports/                   # Analysis reports
└── tests/
    └── test_detection.py          # Unit tests
```

---

## Installation

### Prerequisites

- Python 3.9 or higher
- 20+ GB free disk space
- Internet connection for data downloads

### Quick Install (Choose One)

**Option 1: No Conda (Pip Only)** - Easiest if you don't have conda

```bash
# Windows: Run the batch script
install_pip.bat

# Or manually:
python -m venv forest_monitor_env
forest_monitor_env\Scripts\activate  (Windows)
source forest_monitor_env/bin/activate  (Linux/Mac)
pip install -r requirements_simple.txt
```

**Option 2: With Conda (Recommended if you have it)**

```bash
# Windows/Linux: Run the script
install.bat  (Windows)
./install.sh  (Linux/Mac)

# Or manually:
conda create -n forest_monitor python=3.10
conda activate forest_monitor
conda install -c conda-forge gdal rasterio geopandas xarray dask scipy pandas
pip install matplotlib seaborn folium plotly scikit-image scikit-learn
```

**Option 3: Google Colab** - If local installation fails

```python
# Open https://colab.research.google.com/
!pip install rasterio geopandas xarray dask matplotlib folium
```

See [INSTALL_PIP_ONLY.md](INSTALL_PIP_ONLY.md) for detailed troubleshooting.

### Verify Installation

```bash
python test_install.py
```

### Create Directories

```bash
mkdir data
mkdir data\raw  (Windows) or data/raw (Linux/Mac)
mkdir data\processed
mkdir data\results
mkdir outputs\figures outputs\maps outputs\reports
```

---

## Quick Start

### 1. Configure Project

Edit `config.py` to set your parameters:

```python
# Edit these values
REGION = {
    'name': 'Riau',  # or 'Aceh', 'Jambi', 'South Sumatra', etc.
    'bbox': [100.0, -1.5, 103.0, 0.5],  # [min_lon, min_lat, max_lon, max_lat]
    'epsg': 4326
}

TIME_PERIOD = {
    'start': '2020-01-01',
    'end': '2024-12-31'
}
```

### 2. Run Complete Analysis

```bash
# Main processing pipeline
python main.py --region riau --start 2020-01-01 --end 2024-12-31

# Or run individual components
python src/data_acquisition.py      # Download data
python src/preprocessing.py         # Preprocess SAR
python src/forest_detection.py      # Detect forest
python src/change_detection.py      # Detect changes
python src/visualization.py         # Create outputs
```

### 3. View Results

Results will be in `outputs/`:
- `figures/` - PNG plots of deforestation over time
- `maps/` - Interactive HTML and GeoJSON files
- `reports/` - Statistical summary reports

---

## Key Features

### 1. Multi-Sensor Approach

Combines two SAR sensors for optimal results:

| Sensor | Band | Strength | Access |
|--------|------|----------|--------|
| **Sentinel-1** | C-band | Frequent revisit, free | Copernicus |
| **ALOS-2** | L-band | Vegetation penetration | Research |

### 2. Detection Methods

#### Backscatter Thresholding
- Uses HV polarization sensitivity to vegetation
- Detects forest vs non-forest based on radar backscatter

#### Change Detection
- Compares backscatter over time
- Identifies abrupt changes (likely deforestation)
- Handles gradual changes (degradation)

#### Temporal Consistency
- Multiple observations to confirm changes
- Reduces false positives from temporary conditions

### 3. Outputs

| Output Type | Format | Description |
|-------------|--------|-------------|
| **Forest cover maps** | GeoTIFF | Annual forest extent |
| **Deforestation maps** | GeoTIFF | Detected change areas |
| **Time series** | CSV/PNG | Metrics over time |
| **Interactive maps** | HTML | Web-based visualization |
| **KMZ files** | KMZ | Google Earth compatible |
| **Summary reports** | PDF | Statistical analysis |

---

## Methodology

### Processing Chain

```
┌─────────────────────────────────────────────────────────────┐
│                   SAR FOREST MONITORING PIPELINE            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. DATA ACQUISITION                                         │
│     ├─ Search Sentinel-1 GRD (HV polarization)             │
│     ├─ Download mosaicked or dense temporal coverage        │
│     └─ Organize by date                                     │
│                                                              │
│  2. PREPROCESSING                                            │
│     ├─ Radiometric calibration (sigma0)                     │
│     ├─ Terrain correction (using SRTM DEM)                  │
│     ├─ Speckle filtering (Lee filter 5x5)                   │
│     └─ Reproject to common grid                             │
│                                                              │
│  3. FOREST MASK GENERATION                                   │
│     ├─ Use HV backscatter threshold (~ -14 dB)              │
│     ├─ Apply multi-temporal filtering                       │
│     ├─ Integrate known forest cover data (Hansen, JPL)      │
│     └─ Create binary forest mask                            │
│                                                              │
│  4. TIME SERIES ANALYSIS                                     │
│     ├─ Calculate monthly median backscatter                 │
│     ├─ Compute temporal variability                         │
│     └─ Identify seasonal patterns                           │
│                                                              │
│  5. CHANGE DETECTION                                         │
│     ├─ Compare consecutive periods                          │
│     ├─ Apply threshold (e.g., >2 dB drop)                   │
│     ├─ Require persistence (2+ observations)               │
│     └─ Remove false positives (water, urban)               │
│                                                              │
│  6. POST-PROCESSING                                          │
│     ├─ Minimum mapping unit (e.g., 1 ha)                    │
│     ├─ Remove isolated pixels                               │
│     ├─ Smooth boundaries                                    │
│     └─ Validate with reference data                        │
│                                                              │
│  7. OUTPUT GENERATION                                        │
│     ├─ Annual forest extent maps                            │
│     ├─ Deforestation extent by year                         │
│     ├─ Hotspot maps                                         │
│     └─ Statistical summary                                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Algorithm Details

#### Forest Detection

**HV Backscatter Method:**
- HV polarization (cross-pol) is sensitive to vegetation volume scattering
- Forests typically have HV backscatter > -14 dB
- Non-forest (bare soil, water) < -16 dB

**Formula:**
```
Forest_Mask = Backscatter_HV > Threshold AND Temporal_Stability < Variability_Threshold
```

#### Deforestation Detection

**Multi-temporal Change Detection:**

1. **Baseline Calculation**
   - Calculate median backscatter for baseline period
   - Establish normal range (mean ± 2*std)

2. **Change Detection**
   - Compare each date to baseline
   - Flag pixels with significant decrease (>2 dB)

3. **Confirmation**
   - Require change to persist in 2+ consecutive dates
   - Remove temporary changes (flood, etc.)

**Formula:**
```
Δσ = σ_t - σ_baseline

Deforestation = Δσ < -2 dB AND Persistence > 2 observations
```

---

## Configuration

### Region-Specific Settings

**Riau (Peatland Forests)**
```python
REGION = {
    'bbox': [100.0, -1.5, 103.0, 0.5],
    'threshold': -13.5,  # Higher for peat forests
    'min_area': 5  # Minimum 5 hectares
}
```

**Aceh (Leuser Ecosystem)**
```python
REGION = {
    'bbox': [96.5, 3.0, 98.5, 5.0],
    'threshold': -14.5,  # Mountain forests
    'min_area': 10  # Larger minimum area
}
```

**Jambi**
```python
REGION = {
    'bbox': [101.5, -2.5, 104.0, -1.0],
    'threshold': -14.0,
    'min_area': 5
}
```

---

## Validation

### Reference Data Sources

| Dataset | Resolution | Coverage | Source |
|---------|------------|----------|--------|
| **Hansen Forest Cover** | 30m | Global | Google Earth Engine |
| **JPL Tropical Forest** | 25m | Tropics | NASA |
| **Indonesia MOEF** | 10m | Indonesia | National |

### Accuracy Metrics

- **Overall Accuracy**: Target >85%
- **Kappa Coefficient**: Target >0.7
- **Commission Error**: <15%
- **Omission Error**: <20%

---

## Performance Considerations

### Computational Requirements

| Processing Step | Time (approx.) | Memory | Disk |
|-----------------|----------------|--------|------|
| Data download | 1-2 hours | 2 GB | 20 GB |
| Preprocessing | 2-4 hours | 8 GB | 40 GB |
| Forest detection | 1-2 hours | 16 GB | 10 GB |
| Change detection | 2-3 hours | 16 GB | 15 GB |
| **Total** | **6-11 hours** | **16 GB** | **85 GB** |

### Optimization Tips

1. **Use Google Earth Engine** for initial exploration
2. **Process by tiles** for large regions
3. **Use Dask** for parallel processing
4. **Cache intermediate results**
5. **Use cloud resources** (Google Colab, AWS)

---

## Known Limitations

1. **Cloud Conditions**
   - Extreme rain may affect backscatter
   - Flood events can be confused with deforestation

2. **Topography**
   - Mountainous areas have geometric distortions
   - Terrain correction is critical

3. **Regrowth**
   - Secondary growth may be detected as forest
   - Plantation vs natural forest difficult to distinguish

4. **Temporal Resolution**
   - Deforestation between dates may be missed
   - Rapid clearing needs frequent monitoring

---

## Troubleshooting

### Common Issues

**Issue: Low backscatter values**
- Check radiometric calibration
- Verify terrain correction
- Check for floods in the area

**Issue: Too many false positives**
- Increase persistence threshold
- Add water mask
- Use multi-temporal filtering

**Issue: Missed small clearings**
- Lower minimum mapping unit
- Use higher resolution mode (if available)
- Verify temporal resolution

---

## Citation

If you use this project for research, please cite:

```bibtex
@software{sumatra_forest_monitor,
  title={Sumatra Forest Monitoring: SAR-based Deforestation Detection},
  author={Your Name},
  year={2025},
  url={https://github.com/yourusername/sumatra_forest_monitor}
}
```

---

## References

### Key Publications

1. **ALOS-2 and Sentinel-1 for Sumatra**
   - Balling et al. (2024). "ALOS-2 PALSAR-2 ScanSAR and Sentinel-1 data for timely tropical forest disturbance mapping: A case study for Sumatra, Indonesia"
   - [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1569843224003480)

2. **Near-real Time Deforestation Monitoring**
   - Reiche et al. (2018). "Improving near-real time deforestation monitoring in tropical dry forests using combined Sentinel-1, ALOS-2 PALSAR-2, and Landsat data"
   - Remote Sensing of Environment

3. **Hansen Global Forest Cover**
   - Hansen et al. (2013). "High-resolution global maps of 21st-century forest cover change"
   - Science

---

## Contributing

Contributions welcome! Areas for improvement:

- [ ] Add ALOS-2 data processing
- [ ] Implement deep learning detection
- [ ] Add near-real-time alerts
- [ ] Integrate additional validation data
- [ ] Optimize for cloud processing

---

## License

MIT License - See LICENSE file for details

---

## Contact

For questions or issues:
- GitHub Issues: [Create an issue]
- Email: your.email@example.com

---

**Last Updated:** January 2025

**Status:** Active Development

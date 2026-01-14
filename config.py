"""
Sumatra Forest Monitoring - Configuration File
"""

# =============================================================================
# PROJECT SETTINGS
# =============================================================================

PROJECT_NAME = "sumatra_forest_monitor"
PROJECT_VERSION = "1.0.0"

# Base directories
BASE_DIR = "."  # Current directory
DATA_DIR = "data"
RAW_DATA_DIR = f"{DATA_DIR}/raw"
PROCESSED_DATA_DIR = f"{DATA_DIR}/processed"
RESULTS_DIR = f"{DATA_DIR}/results"
OUTPUT_DIR = "outputs"
FIGURES_DIR = f"{OUTPUT_DIR}/figures"
MAPS_DIR = f"{OUTPUT_DIR}/maps"
REPORTS_DIR = f"{OUTPUT_DIR}/reports"

# =============================================================================
# REGION DEFINITIONS
# =============================================================================

# Predefined regions in Sumatra
REGIONS = {
    "riau": {
        "name": "Riau",
        "description": "Riau province - peatland forests",
        "bbox": [100.0, -1.5, 103.0, 0.5],  # [min_lon, min_lat, max_lon, max_lat]
        "epsg": 4326,
        "forest_threshold": -13.5,  # HV backscatter threshold (dB)
        "min_area_ha": 5,  # Minimum mapping unit in hectares
        "primary_forest": True,  # Focus on primary forest
    },
    "aceh": {
        "name": "Aceh",
        "description": "Aceh province - Leuser Ecosystem",
        "bbox": [96.5, 3.0, 98.5, 5.0],
        "epsg": 4326,
        "forest_threshold": -14.5,  # Mountain forests
        "min_area_ha": 10,
        "primary_forest": True,
    },
    "jambi": {
        "name": "Jambi",
        "description": "Jambi province",
        "bbox": [101.5, -2.5, 104.0, -1.0],
        "epsg": 4326,
        "forest_threshold": -14.0,
        "min_area_ha": 5,
        "primary_forest": False,
    },
    "south_sumatra": {
        "name": "South Sumatra",
        "description": "South Sumatra province",
        "bbox": [102.0, -4.5, 105.0, -3.0],
        "epsg": 4326,
        "forest_threshold": -14.0,
        "min_area_ha": 5,
        "primary_forest": False,
    },
    "west_sumatra": {
        "name": "West Sumatra",
        "description": "West Sumatra province",
        "bbox": [98.5, -2.0, 101.0, 0.0],
        "epsg": 4326,
        "forest_threshold": -14.5,
        "min_area_ha": 8,
        "primary_forest": True,
    },
    "north_sumatra": {
        "name": "North Sumatra",
        "description": "North Sumatra province",
        "bbox": [97.0, 0.5, 100.0, 2.5],
        "epsg": 4326,
        "forest_threshold": -14.0,
        "min_area_ha": 5,
        "primary_forest": False,
    },
    "bengkulu": {
        "name": "Bengkulu",
        "description": "Bengkulu province",
        "bbox": [101.0, -4.0, 103.5, -2.5],
        "epsg": 4326,
        "forest_threshold": -14.0,
        "min_area_ha": 5,
        "primary_forest": False,
    },
    "lampung": {
        "name": "Lampung",
        "description": "Lampung province",
        "bbox": [103.0, -6.0, 106.0, -4.0],
        "epsg": 4326,
        "forest_threshold": -13.5,
        "min_area_ha": 5,
        "primary_forest": False,
    },
    # National Parks and Protected Areas
    "leuser": {
        "name": "Leuser Ecosystem",
        "description": "Leuser Ecosystem - UNESCO site",
        "bbox": [96.5, 3.0, 98.0, 4.5],
        "epsg": 4326,
        "forest_threshold": -14.5,
        "min_area_ha": 10,
        "primary_forest": True,
    },
    "kerinci_seblat": {
        "name": "Kerinci Seblat National Park",
        "description": "Kerinci Seblat - World Heritage Site",
        "bbox": [100.5, -2.5, 102.5, -1.0],
        "epsg": 4326,
        "forest_threshold": -14.5,
        "min_area_ha": 10,
        "primary_forest": True,
    },
    "bukit_barisan": {
        "name": "Bukit Barisan Selatan National Park",
        "description": "Bukit Barisan Selatan National Park",
        "bbox": [103.5, -5.0, 104.5, -4.0],
        "epsg": 4326,
        "forest_threshold": -14.0,
        "min_area_ha": 10,
        "primary_forest": True,
    },
    "tesso_nilo": {
        "name": "Tesso Nilo National Park",
        "description": "Tesso Nilo - Riau",
        "bbox": [100.5, -0.5, 101.5, 0.0],
        "epsg": 4326,
        "forest_threshold": -13.5,
        "min_area_ha": 5,
        "primary_forest": True,
    },
    # Entire Sumatra (for testing)
    "sumatra_all": {
        "name": "All Sumatra",
        "description": "Entire Sumatra island",
        "bbox": [95.0, -6.0, 106.0, 6.0],
        "epsg": 4326,
        "forest_threshold": -14.0,
        "min_area_ha": 5,
        "primary_forest": False,
    },
}

# Active region (set via command line)
ACTIVE_REGION = "riau"  # Default

# =============================================================================
# DATA ACQUISITION SETTINGS
# =============================================================================

# Sentinel-1 settings
S1 = {
    "sensor": "S1",  # Sentinel-1
    "product_type": "GRD",  # Ground Range Detected (for forest monitoring)
    "acquisition_mode": "IW",  # Interferometric Wide
    "polarization": ["HV", "VV"],  # Cross-pol for forest, co-pol for reference
    "resolution": "IGH",  # Medium High (10m)
    "orbit_direction": ["Descending", "Ascending"],
    "start_date": "2020-01-01",
    "end_date": "2024-12-31",
    "max_cloud_cover": None,  # SAR is all-weather
}

# Data sources
DATA_SOURCES = {
    "copernicus": {
        "url": "https://dataspace.copernicus.eu/",
        "name": "Copernicus Data Space Ecosystem",
        "api": True,
    },
    "asf": {
        "url": "https://search.asf.alaska.edu/",
        "name": "ASF DAAC",
        "api": True,
    },
    "gee": {
        "url": "https://earthengine.google.com/",
        "name": "Google Earth Engine",
        "api": True,
    },
}

# =============================================================================
# PREPROCESSING SETTINGS
# =============================================================================

PREPROCESSING = {
    # Radiometric correction
    "radiometric": {
        "calibration": "sigma0",  # Sigma nought calibration
        "dB": True,  # Convert to decibels
    },
    # Speckle filtering
    "speckle_filter": {
        "algorithm": "Lee",  # Lee filter
        "size": 5,  # 5x5 window
    },
    # Terrain correction
    "terrain": {
        "dem": "SRTM",  # Shuttle Radar Topography Mission
        "resolution": 30,  # meters
    },
    # Reprojection
    "projection": {
        "target_epsg": 4326,  # WGS84
        "resampling": "bilinear",
    },
}

# =============================================================================
# FOREST DETECTION SETTINGS
# =============================================================================

FOREST_DETECTION = {
    # Backscatter thresholds (dB)
    "thresholds": {
        "forest_min": -14.0,  # Minimum backscatter for forest
        "forest_max": -5.0,  # Maximum backscatter for forest
        "non_forest_max": -16.0,  # Maximum for non-forest
    },
    # Temporal filtering
    "temporal": {
        "min_observations": 5,  # Minimum observations for classification
        "stability_threshold": 2.0,  # Max std dev for stable forest (dB)
        "consistency_threshold": 0.7,  # Min forest proportion over time
    },
    # Reference data integration
    "reference": {
        "use_hansen": True,  # Use Hansen forest cover as reference
        "use_jpl": True,  # Use JPL tropical forest data
        "hansen_threshold": 50,  # Canopy cover threshold (%)
    },
}

# =============================================================================
# CHANGE DETECTION SETTINGS
# =============================================================================

CHANGE_DETECTION = {
    # Change thresholds
    "thresholds": {
        "deforestation_dB": -2.0,  # Backscatter drop indicating deforestation
        "degradation_dB": -1.0,  # Smaller drop indicating degradation
        "regrowth_dB": 1.0,  # Increase indicating regrowth
    },
    # Temporal requirements
    "temporal": {
        "min_observation_change": 2,  # Confirm change in N+ observations
        "max_change_interval_days": 48,  # Max days between change observations
        "min_baseline_days": 90,  # Minimum baseline period (days)
    },
    # Spatial filtering
    "spatial": {
        "min_patch_size_pixels": 10,  # Minimum patch size
        "min_patch_size_ha": 5,  # Minimum mapping unit (hectares)
        "buffer_size_m": 30,  # Buffer around changes (meters)
    },
    # Masking
    "masks": {
        "water": True,  # Mask water bodies
        "urban": True,  # Mask urban areas
        "plantation": False,  # Don't mask plantations (may be target)
    },
}

# =============================================================================
# VISUALIZATION SETTINGS
# =============================================================================

VISUALIZATION = {
    # Figure settings
    "figure": {
        "dpi": 300,
        "format": "png",
        "figsize": (12, 10),
    },
    # Color schemes
    "colors": {
        "forest": "#228B22",  # Forest Green
        "non_forest": "#DEB887",  # Burlywood
        "water": "#4169E1",  # Royal Blue
        "deforestation": "#FF4500",  # Orange Red
        "degradation": "#FFD700",  # Gold
        "regrowth": "#90EE90",  # Light Green
        "cloud": "#808080",  # Gray
    },
    # Colormaps
    "colormaps": {
        "backscatter": "terrain",  # Rugged terrain colormap
        "change": "RdYlGn",  # Red-Yellow-Green
        "forest": "Greens",  # Green shades
        "deforestation": "Reds",  # Red shades
    },
    # Map settings
    "map": {
        "basemap": "OpenStreetMap",  # Background map
        "zoom_level": 8,  # Default zoom
        "opacity": 0.7,  # Layer opacity
    },
}

# =============================================================================
# OUTPUT SETTINGS
# =============================================================================

OUTPUTS = {
    # Raster outputs
    "raster": {
        "format": "GeoTIFF",
        "compression": "LZW",  # Lossless compression
        "nodata": -9999,
    },
    # Vector outputs
    "vector": {
        "format": "GeoJSON",
        "crs": "EPSG:4326",
    },
    # Time series outputs
    "timeseries": {
        "format": "CSV",
        "include_confidence": True,
        "include_area_ha": True,
    },
    # Report settings
    "report": {
        "format": "PDF",
        "include_maps": True,
        "include_timeseries": True,
        "include_statistics": True,
    },
}

# =============================================================================
# VALIDATION SETTINGS
# =============================================================================

VALIDATION = {
    # Reference datasets
    "datasets": {
        "hansen": {
            "use": True,
            "resolution": 30,  # meters
            "year": 2020,
        },
        "jpl_tropical_forest": {
            "use": True,
            "resolution": 25,  # meters
            "year": 2020,
        },
    },
    # Accuracy metrics
    "metrics": {
        "overall_accuracy": True,
        "kappa": True,
        "precision": True,
        "recall": True,
        "f1_score": True,
        "confusion_matrix": True,
    },
    # Sample settings
    "sampling": {
        "n_samples": 1000,  # Number of validation samples
        "stratified": True,  # Stratified sampling
        "random_seed": 42,
    },
}

# =============================================================================
# COMPUTATIONAL SETTINGS
# =============================================================================

COMPUTING = {
    # Parallel processing
    "parallel": {
        "use_parallel": True,
        "n_workers": -1,  # -1 = use all cores
        "chunk_size": 1000,  # Processing chunk size
    },
    # Memory management
    "memory": {
        "max_memory_gb": 16,  # Maximum memory to use
        "use_dask": True,  # Use Dask for out-of-core processing
        "chunk_size_mb": 100,  # Chunk size for dask arrays
    },
    # Tiling
    "tiling": {
        "use_tiles": True,  # Process large regions in tiles
        "tile_size_km": 50,  # Tile size in kilometers
        "overlap_pixels": 100,  # Overlap between tiles
    },
}

# =============================================================================
# LOGGING SETTINGS
# =============================================================================

LOGGING = {
    "level": "INFO",  # DEBUG, INFO, WARNING, ERROR
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": f"{OUTPUT_DIR}/processing.log",
    "console": True,
}

# =============================================================================
# GOOGLE EARTH ENGINE SETTINGS (Optional)
# =============================================================================

GEE = {
    "use": True,  # Use GEE for data exploration and quick analysis
    "service_account": False,  # Use service account (for production)
    "project": "earthengine-legacy",  # GEE project
}

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_region_config(region_name):
    """Get configuration for a specific region."""
    region_name = region_name.lower().replace(" ", "_").replace("-", "_")
    if region_name in REGIONS:
        return REGIONS[region_name]
    else:
        available = list(REGIONS.keys())
        raise ValueError(
            f"Region '{region_name}' not found. Available regions: {available}"
        )


def get_active_region():
    """Get the currently active region configuration."""
    return get_region_config(ACTIVE_REGION)


def update_active_region(region_name):
    """Update the active region."""
    global ACTIVE_REGION
    ACTIVE_REGION = region_name
    return get_region_config(region_name)


def get_bbox_string():
    """Get bounding box as formatted string."""
    region = get_active_region()
    bbox = region["bbox"]
    return f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"


def get_output_filename(prefix, suffix="", extension=".tif"):
    """Generate standardized output filename."""
    region = get_active_region()["name"].lower().replace(" ", "_")
    date_str = f"{S1['start_date']}_{S1['end_date']}"
    return f"{OUTPUT_DIR}/{prefix}_{region}_{date_str}{suffix}{extension}"


if __name__ == "__main__":
    # Test configuration
    print("Sumatra Forest Monitor - Configuration")
    print(f"Active Region: {ACTIVE_REGION}")
    print(f"Region Config: {get_active_region()}")
    print(f"Bounding Box: {get_bbox_string()}")

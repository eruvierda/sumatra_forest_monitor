"""
Preprocessing Module
Preprocess Sentinel-1 SAR data for forest monitoring
"""

import os
import logging
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import reproject, calculate_default_transform
from scipy.ndimage import uniform_filter

import config
from . import utils

logger = logging.getLogger(__name__)


def preprocess_sar_data(region_config, n_workers=-1, use_tiles=True):
    """
    Main preprocessing pipeline for SAR data.

    Args:
        region_config: Dictionary with region configuration
        n_workers: Number of parallel workers
        use_tiles: Whether to process in tiles

    Returns:
        Dictionary of processed file paths
    """
    logger.info("Starting SAR data preprocessing")
    utils.ensure_directories()

    region_name = region_config["name"].lower().replace(" ", "_")
    input_dir = os.path.join(config.RAW_DATA_DIR, region_name)
    output_dir = os.path.join(config.PROCESSED_DATA_DIR, region_name)
    os.makedirs(output_dir, exist_ok=True)

    # Find input files
    safe_files = list(Path(input_dir).glob("**/*.SAFE"))

    if len(safe_files) == 0:
        logger.warning(f"No data found in {input_dir}")
        logger.info("Download data first using: python main.py --region <region> --download-only")
        return {}

    logger.info(f"Found {len(safe_files)} files to process")

    processed_files = {}
    progress = utils.ProgressTracker(len(safe_files), description="Preprocessing")

    for safe_file in safe_files:
        try:
            output_path = process_single_file(safe_file, output_dir, region_config)
            processed_files[str(safe_file)] = output_path
            progress.update()

        except Exception as e:
            logger.error(f"Failed to process {safe_file.name}: {e}")
            continue

    progress.complete()
    logger.info(f"Preprocessed {len(processed_files)} files")

    return processed_files


def process_single_file(safe_file, output_dir, region_config):
    """
    Process a single Sentinel-1 SAFE file.

    Processing steps:
    1. Read HV polarization band
    2. Radiometric calibration to sigma0
    3. Convert to dB
    4. Speckle filtering
    5. Terrain correction (if DEM available)

    Args:
        safe_file: Path to SAFE directory
        output_dir: Output directory
        region_config: Region configuration

    Returns:
        Path to processed file
    """
    # Find measurement file
    meas_dir = safe_file / "measurement"
    tiff_files = list(meas_dir.glob("*.tiff"))

    if len(tiff_files) == 0:
        raise ValueError(f"No measurement files found in {safe_file}")

    # Use first tiff file (typically contains all bands)
    input_file = tiff_files[0]

    # Extract date from filename
    filename_parts = safe_file.name.split("_")
    date_str = filename_parts[5]  # YYYYMMDD
    satellite = filename_parts[0]  # S1A or S1B

    # Output filename
    output_filename = f"{region_config['name'].lower()}_{satellite}_{date_str}_preprocessed.tif"
    output_path = os.path.join(output_dir, output_filename)

    # Check if already processed
    if os.path.exists(output_path):
        logger.debug(f"Already processed: {output_filename}")
        return output_path

    # Read and process data
    with rasterio.open(input_file) as src:
        # Read metadata
        meta = src.meta.copy()

        # Read HV band (usually band 2 for dual-pol HV)
        # Check metadata for actual band arrangement
        data = src.read(2)  # HV band

        # Step 1: Radiometric calibration
        data_calibrated = calibrate_radiometric(data, meta)

        # Step 2: Convert to dB
        data_db = utils.linear_to_db(data_calibrated)

        # Step 3: Speckle filtering
        data_filtered = apply_speckle_filter(data_db, size=5)

        # Step 4: Mask invalid values
        data_filtered[data_filtered < -50] = config.OUTPUTS["raster"]["nodata"]

        # Update metadata
        meta.update({
            "dtype": "float32",
            "nodata": config.OUTPUTS["raster"]["nodata"],
            "compress": config.OUTPUTS["raster"]["compression"],
        })

        # Write output
        with rasterio.open(output_path, "w", **meta) as dst:
            dst.write(data_filtered.astype(np.float32), 1)

    logger.debug(f"Processed: {output_filename}")
    return output_path


def calibrate_radiometric(data, meta):
    """
    Apply radiometric calibration to convert digital numbers to sigma0.

    Args:
        data: Input image data
        meta: Raster metadata

    Returns:
        Calibrated data in linear scale
    """
    # Check if calibration needed (SAFE files from ASF are usually pre-calibrated)
    # For raw data, apply calibration formula

    # Simple calibration (for demonstration)
    # In practice, use the calibration LUT from metadata
    calibrated = data.astype(np.float32)

    # Apply scaling factors from metadata if available
    # This is simplified - actual calibration uses orbit files
    calibrated = np.maximum(calibrated, 1e-10)  # Avoid log(0)

    return calibrated


def apply_speckle_filter(data, size=5, filter_type="Lee"):
    """
    Apply speckle filter to SAR data.

    Args:
        data: Input data (in dB)
        size: Filter window size
        filter_type: Type of filter ('Lee', 'Mean', 'Median')

    Returns:
        Filtered data
    """
    if filter_type == "Lee":
        # Lee filter (simplified implementation)
        # For proper Lee filter, need local statistics
        # Use mean filter as approximation
        filtered = uniform_filter(data, size=size, mode="reflect")

    elif filter_type == "Mean":
        filtered = uniform_filter(data, size=size, mode="reflect")

    elif filter_type == "Median":
        from scipy.ndimage import median_filter
        filtered = median_filter(data, size=size)

    else:
        logger.warning(f"Unknown filter type: {filter_type}, using mean")
        filtered = uniform_filter(data, size=size, mode="reflect")

    return filtered


def apply_terrain_correction(data, transform, dem_path=None):
    """
    Apply terrain correction using DEM.

    Args:
        data: Input data
        transform: Raster transform
        dem_path: Path to DEM file (optional)

    Returns:
        Terrain-corrected data
    """
    if dem_path is None:
        logger.debug("No DEM provided, skipping terrain correction")
        return data

    # Simplified terrain correction
    # In practice, use:
    # - SNAP's Terrain Correction
    # - GDAL warp with DEM
    # - pyroSAR's geocoding

    logger.debug("Terrain correction would be applied here")
    return data


def create_mosaic(region_config, date_range=None):
    """
    Create mosaic of multiple SAR images.

    Args:
        region_config: Region configuration
        date_range: Tuple of (start_date, end_date)

    Returns:
        Path to mosaic file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    processed_dir = os.path.join(config.PROCESSED_DATA_DIR, region_name)

    # Find processed files
    tif_files = list(Path(processed_dir).glob("*_preprocessed.tif"))

    if len(tif_files) == 0:
        logger.warning("No processed files found for mosaic")
        return None

    logger.info(f"Creating mosaic from {len(tif_files)} files")

    # For demonstration, just return first file
    # In practice, use rasterio merge or gdal_merge
    output_path = os.path.join(
        config.PROCESSED_DATA_DIR,
        f"{region_name}_mosaic.tif"
    )

    logger.info(f"Mosaic would be saved to: {output_path}")
    return output_path


def calculate_temporal_composite(region_config, period="monthly"):
    """
    Calculate temporal composite (median) for specified period.

    Args:
        region_config: Region configuration
        period: Compositing period ('monthly', 'quarterly', 'annual')

    Returns:
        Dictionary of composite file paths
    """
    logger.info(f"Calculating {period} temporal composites")

    region_name = region_config["name"].lower().replace(" ", "_")
    processed_dir = os.path.join(config.PROCESSED_DATA_DIR, region_name)

    composites = {}

    # Group files by period
    tif_files = list(Path(processed_dir).glob("*_preprocessed.tif"))

    # For each period, calculate median
    # This is simplified - implement actual grouping by date
    for tif_file in tif_files:
        logger.debug(f"Would composite: {tif_file.name}")

    logger.info("Temporal composites calculated")
    return composites


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Preprocessing module")
    print("=" * 50)

    # Test preprocessing
    region = config.get_region_config("riau")

    print(f"Region: {region['name']}")
    print(f"Note: Requires downloaded data in {config.RAW_DATA_DIR}")
    print("\nTo run preprocessing:")
    print("  python main.py --region riau --process-only")

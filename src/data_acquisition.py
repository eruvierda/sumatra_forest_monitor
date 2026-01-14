"""
Data Acquisition Module
Download and manage Sentinel-1 SAR data for Sumatra forest monitoring
"""

import os
import logging
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

import config
from . import utils

logger = logging.getLogger(__name__)


def download_from_gee(region_config):
    """
    Download/preprocess data using Google Earth Engine.

    This function uses Google Earth Engine to directly access Sentinel-1 data
    and export it for local processing.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        List of downloaded file paths
    """
    try:
        import ee

        ee.Initialize()
        logger.info("Google Earth Engine initialized")

    except Exception as e:
        logger.error(f"Could not initialize Earth Engine: {e}")
        logger.info("Install with: pip install earthengine-api")
        raise

    bbox = region_config["bbox"]
    start_date = config.S1["start_date"]
    end_date = config.S1["end_date"]

    logger.info(f"Fetching Sentinel-1 data for {region_config['name']}")
    logger.info(f"Date range: {start_date} to {end_date}")

    # Create region geometry
    region = ee.Geometry.Rectangle(bbox)

    # Get Sentinel-1 collection
    # Use GRD (Ground Range Detected) for forest monitoring
    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(region)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "HV"))
        .filter(ee.Filter.eq("instrumentMode", "IW"))
    )

    # Get collection info
    count = s1.size().getInfo()
    logger.info(f"Found {count} Sentinel-1 images")

    if count == 0:
        logger.warning("No images found for the specified criteria")
        return []

    # Get image dates
    dates = s1.aggregate_array("system:time_start").getInfo()
    dates = [datetime.fromtimestamp(d / 1000).strftime("%Y-%m-%d") for d in dates]

    logger.info(f"Image dates: {min(dates)} to {max(dates)}")

    # Create output directory
    output_dir = os.path.join(config.RAW_DATA_DIR, region_config["name"].lower().replace(" ", "_"))
    os.makedirs(output_dir, exist_ok=True)

    downloaded_files = []

    # Export strategy options
    # Note: This is a simplified example. Actual exports require:
    # 1. Sufficient GEE quota
    # 2. Cloud bucket setup (for large exports)
    # 3. Long processing time

    logger.info("To export data from GEE, use:")
    logger.info("1. GEE Code Editor (web interface)")
    logger.info("2. ee.batch.Export.image.toDrive()")
    logger.info("3. ee.batch.Export.image.toAsset()")

    return downloaded_files


def download_sentinel1_data(region_config):
    """
    Download Sentinel-1 data using pyroSAR.

    This function searches for and downloads Sentinel-1 GRD data
    for the specified region and time period.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        List of downloaded file paths
    """
    try:
        from pyroSAR import identify, drill
        from pyroSAR.ancillary import find_datasets
    except ImportError:
        logger.error("pyroSAR not installed. Install with: pip install pyroSAR")
        raise

    bbox = region_config["bbox"]
    start_date = config.S1["start_date"]
    end_date = config.S1["end_date"]

    region_name = region_config["name"].lower().replace(" ", "_")
    output_dir = os.path.join(config.RAW_DATA_DIR, region_name)
    os.makedirs(output_dir, exist_ok=True)

    logger.info(f"Searching for Sentinel-1 data over {region_config['name']}")
    logger.info(f"Bounding box: {bbox}")
    logger.info(f"Date range: {start_date} to {end_date}")

    # Search for scenes using pyroSAR drill
    # Note: This requires SciHub credentials or ASF API
    try:
        scenes = drill(
            sensor=config.S1["sensor"],
            product_type=config.S1["product_type"],
            acquisition_mode=config.S1["acquisition_mode"],
            bbox=bbox,
            start=start_date,
            end=end_date,
            polarisation=config.S1["polarization"],
        )

        logger.info(f"Found {len(scenes)} scenes")

        if len(scenes) == 0:
            logger.warning("No scenes found. Check:")
            logger.warning("  - Date range is correct")
            logger.warning("  - Region has coverage")
            logger.warning("  - API credentials are configured")
            return []

    except Exception as e:
        logger.error(f"Error searching for scenes: {e}")
        logger.info("\nAlternative: Use ASF DAAC search")
        logger.info("1. Visit: https://search.asf.alaska.edu/")
        logger.info("2. Download manually")
        logger.info("3. Place in: {}".format(output_dir))
        return []

    # Filter scenes (optional)
    # - Prefer descending orbit for consistency
    # - Limit to specific polarization
    filtered_scenes = []
    for scene in scenes:
        # Add custom filtering logic here
        filtered_scenes.append(scene)

    logger.info(f"Filtered to {len(filtered_scenes)} scenes")

    # Download scenes
    downloaded_files = []
    progress = utils.ProgressTracker(len(filtered_scenes), description="Downloading")

    for i, scene in enumerate(filtered_scenes):
        try:
            logger.info(f"Downloading scene {i+1}/{len(filtered_scenes)}: {scene.scene_id}")

            # Download using pyroSAR
            # Note: Requires configured API credentials
            # scene.scene = scene.get_scene(outputdir=output_dir)

            downloaded_files.append(scene.scene)
            progress.update()

        except Exception as e:
            logger.error(f"Failed to download {scene.scene_id}: {e}")
            continue

    progress.complete()

    logger.info(f"Downloaded {len(downloaded_files)} scenes to {output_dir}")
    return downloaded_files


def download_from_asf(region_config):
    """
    Download Sentinel-1 data from ASF DAAC using asf-search.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        List of downloaded file paths
    """
    try:
        import asf_search as asf
    except ImportError:
        logger.error("asf-search not installed. Install with: pip install asf-search")
        raise

    bbox = region_config["bbox"]
    start_date = config.S1["start_date"]
    end_date = config.S1["end_date"]

    region_name = region_config["name"].lower().replace(" ", "_")
    output_dir = os.path.join(config.RAW_DATA_DIR, region_name)
    os.makedirs(output_dir, exist_ok=True)

    logger.info(f"Searching ASF DAAC for {region_config['name']}")

    # Search ASF for Sentinel-1 data
    wkt = f"POLYGON(({bbox[0]} {bbox[1]}, {bbox[2]} {bbox[1]}, {bbox[2]} {bbox[3]}, {bbox[0]} {bbox[3]}, {bbox[0]} {bbox[1]}))"

    results = asf.search(
        platform=asf.PLATFORM.SENTINEL1,
        processingLevel=asf.PRODUCT_TYPE.GRD,
        beamMode=asf.BEAMMODE.IW,
        polarization=asf.POLARIZATION.HV_HV,  # Cross-pol for forest
        start=start_date,
        end=end_date,
        intersectsWith=wkt,
        maxResults=1000,
    )

    logger.info(f"Found {len(results)} scenes via ASF DAAC")

    if len(results) == 0:
        logger.warning("No scenes found")
        return []

    # Download options
    download_opts = asf.ASFDownloadableProduct(
        download_manager="aria",  # or "wget", "curl"
        directory=output_dir,
    )

    downloaded_files = []
    progress = utils.ProgressTracker(len(results), description="Downloading from ASF")

    for result in results:
        try:
            logger.info(f"Downloading: {result.properties['fileID']}")
            # result.download(path=output_dir)  # Commented out - would download
            progress.update()
            # downloaded_files.append(os.path.join(output_dir, result.properties['fileName']))

        except Exception as e:
            logger.error(f"Failed to download {result.properties['fileID']}: {e}")
            continue

    progress.complete()

    logger.info(f"Download complete: {len(downloaded_files)} files")
    return downloaded_files


def download_reference_data(region_config):
    """
    Download reference forest cover data (Hansen, JPL).

    Args:
        region_config: Dictionary with region configuration

    Returns:
        Dictionary of downloaded file paths
    """
    logger.info("Downloading reference forest cover data")

    # This would download Hansen Global Forest Change data
    # or JPL Tropical Forest data for the region

    # For now, note that this data can be accessed via GEE
    logger.info("Reference data available via Google Earth Engine:")
    logger.info("  - Hansen: UMD/hansen/global_forest_change_2023_v1_10")
    logger.info("  - JPL: JPL/GIMT/GlobalForestCover/v0")

    return {"hansen": None, "jpl": None}


def organize_downloaded_data(region_config):
    """
    Organize downloaded data by date and processing status.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        Organized file structure
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    data_dir = os.path.join(config.RAW_DATA_DIR, region_name)

    logger.info(f"Organizing data in {data_dir}")

    # Scan directory for Sentinel-1 SAFE files
    safe_files = list(Path(data_dir).glob("*.SAFE"))

    logger.info(f"Found {len(safe_files)} SAFE files")

    # Organize by date
    organized = {}
    for safe_file in safe_files:
        # Extract date from filename (pattern: S1A_IW_GRDH_1SDV_YYYYMMDD_...)
        try:
            parts = safe_file.name.split("_")
            date_str = parts[5]
            date_obj = datetime.strptime(date_str, "%Y%m%d")

            if date_obj not in organized:
                organized[date_obj] = []
            organized[date_obj].append(safe_file)

        except (IndexError, ValueError):
            logger.warning(f"Could not parse date from {safe_file.name}")

    # Print summary
    logger.info(f"Organized data covers {len(organized)} unique dates")
    if len(organized) > 0:
        dates_sorted = sorted(organized.keys())
        logger.info(f"Date range: {dates_sorted[0]} to {dates_sorted[-1]}")

    return organized


def create_data_manifest(region_config):
    """
    Create a manifest of all downloaded data.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        Pandas DataFrame with manifest
    """
    import pandas as pd

    region_name = region_config["name"].lower().replace(" ", "_")
    data_dir = os.path.join(config.RAW_DATA_DIR, region_name)

    logger.info("Creating data manifest")

    # Scan for files
    safe_files = list(Path(data_dir).glob("**/*.SAFE"))

    manifest_data = []
    for safe_file in safe_files:
        try:
            parts = safe_file.name.split("_")

            entry = {
                "filename": safe_file.name,
                "satellite": parts[0],  # S1A or S1B
                "mode": parts[2],  # IW
                "product_type": parts[3],  # GRD
                "polarization": parts[4],  # SDV (Single DV)
                "start_date": parts[5],
                "absolute_orbit": parts[6],
                "mission_take_id": parts[7].split(".")[0],
                "product_unique_id": parts[8].split(".")[0],
                "path": str(safe_file),
                "size_mb": safe_file.stat().st_size / (1024 * 1024),
            }

            manifest_data.append(entry)

        except Exception as e:
            logger.warning(f"Could not parse {safe_file.name}: {e}")

    # Create DataFrame
    manifest = pd.DataFrame(manifest_data)

    if len(manifest) > 0:
        # Convert date
        manifest["date"] = pd.to_datetime(manifest["start_date"], format="%Y%m%d")
        manifest = manifest.sort_values("date")

        # Save manifest
        manifest_file = os.path.join(config.DATA_DIR, f"{region_name}_manifest.csv")
        manifest.to_csv(manifest_file, index=False)
        logger.info(f"Manifest saved to {manifest_file}")

        # Print summary
        logger.info(f"\nManifest Summary:")
        logger.info(f"  Total files: {len(manifest)}")
        logger.info(f"  Total size: {manifest['size_mb'].sum():.2f} MB")
        logger.info(f"  Date range: {manifest['date'].min()} to {manifest['date'].max()}")
        logger.info(f"  Satellites: {manifest['satellite'].unique().tolist()}")

    return manifest


def verify_downloaded_data(region_config):
    """
    Verify downloaded data integrity.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        Boolean indicating verification status
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    data_dir = os.path.join(config.RAW_DATA_DIR, region_name)

    logger.info("Verifying downloaded data")

    safe_files = list(Path(data_dir).glob("**/*.SAFE"))

    if len(safe_files) == 0:
        logger.warning("No data found to verify")
        return False

    verified_count = 0
    for safe_file in safe_files:
        # Check for essential files
        measurement_file = safe_file / "measurement" / f"{safe_file.name}.SAFE.tiff"
        manifest_file = safe_file / "manifest.safe"

        if measurement_file.exists() and manifest_file.exists():
            verified_count += 1
        else:
            logger.warning(f"Incomplete data: {safe_file.name}")

    logger.info(f"Verified {verified_count}/{len(safe_files)} files")

    return verified_count == len(safe_files)


if __name__ == "__main__":
    # Test data acquisition
    logging.basicConfig(level=logging.INFO)

    print("Testing data acquisition module...")

    # Test with Riau region
    region = config.get_region_config("riau")
    print(f"Testing with region: {region['name']}")

    # Note: Actual download requires API credentials
    print("\nTo use data acquisition:")
    print("1. Configure Copernicus/ASF API credentials")
    print("2. Run: python -m src.data_acquisition")
    print("3. Or use main.py: python main.py --region riau --download-only")

    print("\nAlternative: Manual download")
    print("1. Visit: https://search.asf.alaska.edu/")
    print("2. Search for region")
    print("3. Download GRD HV products")
    print("4. Place in: data/raw/<region_name>/")

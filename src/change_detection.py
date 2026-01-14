"""
Change Detection Module
Detect deforestation using multi-temporal SAR analysis
"""

import os
import logging
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import rasterio
import pandas as pd
import geopandas as gpd

import config
from . import utils

logger = logging.getLogger(__name__)


def detect_deforestation(region_config):
    """
    Main deforestation detection pipeline.

    Detects changes in forest cover over time using multi-temporal SAR data.
    Deforestation is indicated by a significant decrease in HV backscatter.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        Path to deforestation map file
    """
    logger.info("Starting deforestation detection")
    utils.ensure_directories()

    region_name = region_config["name"].lower().replace(" ", "_")
    processed_dir = os.path.join(config.PROCESSED_DATA_DIR, region_name)
    results_dir = os.path.join(config.RESULTS_DIR, region_name)

    # Load multi-temporal SAR data
    sar_files = sorted(Path(processed_dir).glob("*_preprocessed.tif"))

    if len(sar_files) < 2:
        logger.warning("Need at least 2 dates for change detection")
        return None

    logger.info(f"Using {len(sar_files)} dates for change detection")

    # Extract dates from filenames
    dates = extract_dates_from_files(sar_files)

    # Load data as time series
    time_series = load_time_series(sar_files)

    # Calculate baseline (early period)
    n_baseline = max(1, len(sar_files) // 3)
    baseline = np.nanmean(time_series[:n_baseline], axis=0)

    logger.info(f"Baseline calculated from first {n_baseline} images")

    # Detect changes for each time point
    change_maps = []

    for i, (date, data) in enumerate(zip(dates, time_series)):
        if i < n_baseline:
            continue

        # Calculate difference from baseline
        difference = data - baseline

        # Apply deforestation threshold
        deforest_thresh = config.CHANGE_DETECTION["thresholds"]["deforestation_dB"]

        # Deforestation: backscatter decreased by more than threshold
        deforestation_mask = difference < deforest_thresh

        # Apply temporal persistence requirement
        if i > n_baseline + 1:
            # Check if change persists
            previous_changes = np.stack([cm["deforestation"] for cm in change_maps[-2:]])
            persistence_mask = np.sum(previous_changes, axis=0) >= 1

            # Combine: current change AND persistence
            deforestation_mask = deforestation_mask & persistence_mask

        # Apply minimum patch size
        min_area_ha = region_config["min_area_ha"]
        deforestation_mask = filter_small_changes(
            deforestation_mask,
            min_area_ha,
            sar_files[0]
        )

        change_maps.append({
            "date": date,
            "deforestation": deforestation_mask,
            "difference": difference
        })

        logger.debug(f"Processed {date}: detected {np.sum(deforestation_mask)} deforested pixels")

    # Create annual deforestation summaries
    annual_maps = create_annual_summaries(change_maps, dates)

    # Save results
    output_files = save_change_results(annual_maps, region_name, sar_files[0])

    # Calculate statistics
    statistics = calculate_deforestation_statistics(annual_maps, region_name)

    return output_files


def extract_dates_from_files(file_list):
    """Extract dates from filenames."""
    dates = []

    for file_path in file_list:
        try:
            # Pattern: regionname_S1A_YYYYMMDD_preprocessed.tif
            parts = file_path.stem.split("_")
            date_str = parts[2]  # YYYYMMDD
            date = datetime.strptime(date_str, "%Y%m%d")
            dates.append(date)
        except (ValueError, IndexError):
            logger.warning(f"Could not extract date from {file_path.name}")
            dates.append(None)

    return dates


def load_time_series(file_list):
    """
    Load SAR data as 3D time series array.

    Args:
        file_list: List of file paths

    Returns:
        3D numpy array (time, y, x)
    """
    from .forest_detection import load_and_stack_sar
    return load_and_stack_sar(file_list)


def filter_small_changes(binary_mask, min_size_ha, reference_file):
    """Filter small change patches."""
    from .forest_detection import filter_small_patches
    return filter_small_patches(binary_mask, min_size_ha, reference_file)


def create_annual_summaries(change_maps, dates):
    """
    Create annual summaries of deforestation.

    Args:
        change_maps: List of change detection results
        dates: List of dates

    Returns:
        Dictionary of annual maps
    """
    annual_maps = {}

    for change in change_maps:
        year = change["date"].year

        if year not in annual_maps:
            annual_maps[year] = []

        annual_maps[year].append(change["deforestation"])

    # Sum deforestation within each year
    annual_summary = {}

    for year, masks in annual_maps.items():
        # Cumulative deforestation (union of all changes)
        cumulative = np.any(masks, axis=0).astype(np.uint8)
        annual_summary[year] = cumulative

    return annual_summary


def save_change_results(annual_maps, region_name, reference_file):
    """
    Save change detection results.

    Args:
        annual_maps: Dictionary of annual change maps
        region_name: Name of region
        reference_file: Reference file for metadata

    Returns:
        Dictionary of output file paths
    """
    output_files = {}

    with rasterio.open(reference_file) as src:
        meta = src.meta.copy()
        meta.update({
            "dtype": "uint8",
            "nodata": 255,
        })

    results_dir = os.path.join(config.RESULTS_DIR, region_name)
    os.makedirs(results_dir, exist_ok=True)

    # Save each annual map
    for year, change_map in annual_maps.items():
        output_path = os.path.join(
            results_dir,
            f"{region_name}_deforestation_{year}.tif"
        )

        with rasterio.open(output_path, "w", **meta) as dst:
            dst.write(change_map, 1)

        output_files[year] = output_path
        logger.info(f"Saved deforestation map for {year}")

    # Save cumulative map (all years)
    if len(annual_maps) > 0:
        all_years = sorted(annual_maps.keys())
        cumulative = np.zeros_like(list(annual_maps.values())[0])

        for year in all_years:
            cumulative = cumulative | annual_maps[year]

        cumulative_path = os.path.join(
            results_dir,
            f"{region_name}_deforestation_cumulative.tif"
        )

        with rasterio.open(cumulative_path, "w", **meta) as dst:
            dst.write(cumulative.astype(np.uint8), 1)

        output_files["cumulative"] = cumulative_path
        logger.info(f"Saved cumulative deforestation map")

    return output_files


def calculate_deforestation_statistics(annual_maps, region_name):
    """
    Calculate deforestation statistics.

    Args:
        annual_maps: Dictionary of annual change maps
        region_name: Name of region

    Returns:
        Dictionary of statistics
    """
    logger.info("Calculating deforestation statistics")

    statistics = {}

    for year, change_map in annual_maps.items():
        # Get pixel count
        deforested_pixels = np.sum(change_map == 1)

        # Convert to hectares (assuming 10m resolution)
        pixel_area_ha = (10 / 100) ** 2
        deforested_ha = deforested_pixels * pixel_area_ha

        statistics[year] = {
            "year": year,
            "deforested_pixels": int(deforested_pixels),
            "deforested_area_ha": round(deforested_ha, 2),
            "deforested_area_km2": round(deforested_ha / 100, 2),
        }

        logger.info(f"{year}: {deforested_ha:.2f} ha deforested")

    # Create time series DataFrame
    df = pd.DataFrame.from_dict(statistics, orient="index")

    # Save to CSV
    csv_path = os.path.join(config.REPORTS_DIR, f"{region_name}_deforestation_timeseries.csv")
    df.to_csv(csv_path, index=False)

    logger.info(f"Time series saved: {csv_path}")

    return statistics


def detect_hotspots(region_config):
    """
    Identify deforestation hotspots.

    Hotspots are areas with frequent or concentrated deforestation events.

    Args:
        region_config: Region configuration

    Returns:
        Path to hotspot map file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)

    # Load all annual maps
    annual_files = sorted(Path(results_dir).glob(f"{region_name}_deforestation_*.tif"))

    if len(annual_files) == 0:
        logger.warning("No deforestation maps found")
        return None

    # Stack all years
    change_stack = []

    for file_path in annual_files:
        with rasterio.open(file_path) as src:
            data = src.read(1)
            change_stack.append(data)

    # Calculate frequency of deforestation
    frequency = np.sum(change_stack, axis=0)

    # Hotspot: deforested in multiple years OR large contiguous area
    hotspot_mask = frequency >= 2

    # Save hotspot map
    output_path = os.path.join(results_dir, f"{region_name}_hotspots.tif")

    with rasterio.open(annual_files[0]) as src:
        meta = src.meta.copy()

    with rasterio.open(output_path, "w", **meta) as dst:
        dst.write(hotspot_mask.astype(np.uint8), 1)

    logger.info(f"Hotspot map saved: {output_path}")

    return output_path


def export_deforestation_vectors(region_config):
    """
    Export deforestation as vector polygons.

    Args:
        region_config: Region configuration

    Returns:
        Path to vector file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)

    # Find cumulative deforestation map
    cumulative_file = os.path.join(results_dir, f"{region_name}_deforestation_cumulative.tif")

    if not os.path.exists(cumulative_file):
        logger.warning("Cumulative deforestation map not found")
        return None

    # Convert to vector
    with rasterio.open(cumulative_file) as src:
        deforest_data = src.read(1)
        transform = src.transform
        crs = src.crs

    # Rasterize to polygons
    from rasterio.features import shapes

    results = (
        {"properties": {"change_type": "deforestation"}, "geometry": s}
        for s, v in shapes(deforest_data, transform=transform)
        if v == 1
    )

    geoms = list(results)

    # Create GeoDataFrame
    gdf = gpd.GeoDataFrame.from_features(
        [{"geometry": g["geometry"], "properties": g["properties"]} for g in geoms],
        crs=crs
    )

    # Calculate areas
    gdf["area_ha"] = gdf.geometry.area / 10000
    gdf["area_km2"] = gdf["area_ha"] / 100

    # Filter by minimum size
    min_area = region_config["min_area_ha"]
    gdf = gdf[gdf["area_ha"] >= min_area]

    # Save
    output_path = os.path.join(config.MAPS_DIR, f"{region_name}_deforestation.geojson")
    gdf.to_file(output_path, driver="GeoJSON")

    logger.info(f"Deforestation vector exported: {output_path} ({len(gdf)} polygons)")

    return output_path


def create_change_animation(region_config, output_format="gif"):
    """
    Create animation of deforestation over time.

    Args:
        region_config: Region configuration
        output_format: Output format ('gif' or 'mp4')

    Returns:
        Path to animation file
    """
    import matplotlib.pyplot as plt
    import matplotlib.animation as animation

    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)

    # Load annual maps
    annual_files = sorted(Path(results_dir).glob(f"{region_name}_deforestation_*.tif"))

    if len(annual_files) < 2:
        logger.warning("Need at least 2 annual maps for animation")
        return None

    # Load first image to get dimensions
    with rasterio.open(annual_files[0]) as src:
        data = src.read(1)
        extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]

    # Extract years
    years = sorted([int(f.stem.split("_")[-1]) for f in annual_files if f.stem.split("_")[-1].isdigit()])

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 8))

    # Load all images
    images = []
    for year in years:
        file_path = os.path.join(results_dir, f"{region_name}_deforestation_{year}.tif")
        with rasterio.open(file_path) as src:
            data = src.read(1)
        images.append(data)

    # Animation function
    def animate(frame):
        ax.clear()
        im = ax.imshow(images[frame], cmap="Reds", vmin=0, vmax=1, extent=extent)
        ax.set_title(f"Deforestation - {years[frame]}")
        return [im]

    # Create animation
    anim = animation.FuncAnimation(fig, animate, frames=len(images), interval=1000, blit=True)

    # Save
    output_path = os.path.join(config.FIGURES_DIR, f"{region_name}_deforestation_animation.gif")
    anim.save(output_path, writer="pillow", fps=1)

    logger.info(f"Animation saved: {output_path}")

    return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Change Detection Module")
    print("=" * 50)

    region = config.get_region_config("riau")

    print(f"Region: {region['name']}")
    print("\nTo run change detection:")
    print("  python main.py --region riau --process-only")

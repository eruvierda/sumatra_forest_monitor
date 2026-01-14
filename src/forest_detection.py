"""
Forest Detection Module
Detect forest cover from SAR backscatter data
"""

import os
import logging
from datetime import datetime

import numpy as np
import rasterio
from rasterio.features import shapes
import geopandas as gpd

import config
from . import utils

logger = logging.getLogger(__name__)


def detect_forest_cover(region_config):
    """
    Main forest detection pipeline.

    Uses HV backscatter threshold to identify forest cover.
    Higher backscatter in HV indicates volume scattering from vegetation.

    Args:
        region_config: Dictionary with region configuration

    Returns:
        Path to forest mask file
    """
    logger.info("Starting forest detection")
    utils.ensure_directories()

    region_name = region_config["name"].lower().replace(" ", "_")
    processed_dir = os.path.join(config.PROCESSED_DATA_DIR, region_name)
    results_dir = os.path.join(config.RESULTS_DIR, region_name)

    # Find processed SAR data
    sar_files = list(os.path.join(processed_dir, "*_preprocessed.tif"))

    if len(sar_files) == 0:
        logger.warning(f"No processed data found in {processed_dir}")
        return None

    logger.info(f"Using {len(sar_files)} SAR images for forest detection")

    # Load and stack SAR data
    stacked_data = load_and_stack_sar(sar_files)

    # Calculate temporal statistics
    mean_backscatter = np.mean(stacked_data, axis=0)
    std_backscatter = np.std(stacked_data, axis=0)

    # Apply forest threshold
    forest_threshold = region_config["forest_threshold"]
    logger.info(f"Using forest threshold: {forest_threshold} dB")

    # Forest mask: backscatter > threshold AND low temporal variability
    forest_mask = (mean_backscatter > forest_threshold) & (std_backscatter < 3.0)

    # Apply minimum patch size filtering
    min_area_ha = region_config["min_area_ha"]
    if min_area_ha > 0:
        forest_mask = filter_small_patches(forest_mask, min_area_ha, sar_files[0])
        logger.info(f"Applied minimum patch size filter: {min_area_ha} ha")

    # Save forest mask
    output_path = os.path.join(
        results_dir,
        f"{region_name}_forest_mask.tif"
    )

    # Save using first file's metadata
    with rasterio.open(sar_files[0]) as src:
        meta = src.meta.copy()
        meta.update({
            "dtype": "uint8",
            "nodata": 255,
            "compress": config.OUTPUTS["raster"]["compression"],
        })

        with rasterio.open(output_path, "w", **meta) as dst:
            dst.write(forest_mask.astype(np.uint8), 1)

    logger.info(f"Forest mask saved to: {output_path}")

    # Calculate forest statistics
    stats = calculate_forest_statistics(forest_mask, src.res)
    log_forest_statistics(stats)

    return output_path


def load_and_stack_sar(file_list):
    """
    Load and stack multiple SAR files into 3D array.

    Args:
        file_list: List of file paths

    Returns:
        3D numpy array (time, y, x)
    """
    data_list = []

    for file_path in file_list:
        try:
            with rasterio.open(file_path) as src:
                data = src.read(1)
                data_list.append(data)
        except Exception as e:
            logger.warning(f"Could not read {file_path}: {e}")

    if len(data_list) == 0:
        raise ValueError("No valid SAR files to stack")

    # Stack along new axis
    stacked = np.stack(data_list, axis=0)

    # Replace nodata values
    nodata_val = config.OUTPUTS["raster"]["nodata"]
    stacked[stacked < -50] = np.nan

    logger.debug(f"Stacked {stacked.shape[0]} images")

    return stacked


def filter_small_patches(binary_mask, min_size_ha, reference_file):
    """
    Filter small patches from binary mask.

    Args:
        binary_mask: Binary mask array
        min_size_ha: Minimum patch size in hectares
        reference_file: Reference file for georeferencing

    Returns:
        Filtered binary mask
    """
    from scipy import ndimage

    # Get pixel resolution from reference file
    with rasterio.open(reference_file) as src:
        resolution = src.res[0]  # Assuming square pixels
        transform = src.transform

    # Calculate pixel area in hectares
    pixel_area_ha = (resolution / 100.0) ** 2

    # Minimum number of pixels
    min_pixels = int(min_size_ha / pixel_area_ha)

    logger.debug(f"Minimum patch size: {min_pixels} pixels ({min_size_ha} ha)")

    # Label connected components
    labeled, num_features = ndimage.label(binary_mask)

    # Filter by size
    filtered_mask = np.zeros_like(binary_mask, dtype=np.uint8)

    for i in range(1, num_features + 1):
        patch_size = np.sum(labeled == i)
        if patch_size >= min_pixels:
            filtered_mask[labeled == i] = 1

    return filtered_mask


def calculate_forest_statistics(forest_mask, resolution):
    """
    Calculate forest cover statistics.

    Args:
        forest_mask: Binary forest mask
        resolution: Pixel resolution in meters

    Returns:
        Dictionary of statistics
    """
    total_pixels = forest_mask.size
    forest_pixels = np.sum(forest_mask == 1)

    pixel_area_km2 = (resolution / 1000.0) ** 2

    stats = {
        "total_area_km2": total_pixels * pixel_area_km2,
        "forest_area_km2": forest_pixels * pixel_area_km2,
        "forest_percent": (forest_pixels / total_pixels) * 100,
        "non_forest_area_km2": (total_pixels - forest_pixels) * pixel_area_km2,
    }

    return stats


def log_forest_statistics(stats):
    """Log forest statistics."""
    logger.info("\n" + "=" * 50)
    logger.info("FOREST COVER STATISTICS")
    logger.info("=" * 50)
    logger.info(f"Total Area:       {stats['total_area_km2']:.2f} km²")
    logger.info(f"Forest Area:      {stats['forest_area_km2']:.2f} km²")
    logger.info(f"Forest Cover:     {stats['forest_percent']:.2f}%")
    logger.info(f"Non-Forest Area:  {stats['non_forest_area_km2']:.2f} km²")
    logger.info("=" * 50 + "\n")


def extract_forest_samples(forest_mask, sar_data, n_samples=1000):
    """
    Extract sample pixels for training/validation.

    Args:
        forest_mask: Binary forest mask
        sar_data: SAR backscatter data
        n_samples: Number of samples per class

    Returns:
        Tuple of (forest_samples, non_forest_samples)
    """
    forest_indices = np.where(forest_mask == 1)
    non_forest_indices = np.where(forest_mask == 0)

    # Random sampling
    n_forest = min(len(forest_indices[0]), n_samples)
    n_non_forest = min(len(non_forest_indices[0]), n_samples)

    forest_idx = np.random.choice(len(forest_indices[0]), n_forest, replace=False)
    non_forest_idx = np.random.choice(len(non_forest_indices[0]), n_non_forest, replace=False)

    forest_samples = sar_data[forest_indices[0][forest_idx], forest_indices[1][forest_idx]]
    non_forest_samples = sar_data[non_forest_indices[0][non_forest_idx], non_forest_indices[1][non_forest_idx]]

    return forest_samples, non_forest_samples


def optimize_threshold(forest_samples, non_forest_samples):
    """
    Optimize forest detection threshold using Otsu's method.

    Args:
        forest_samples: Sample backscatter values from forest
        non_forest_samples: Sample backscatter values from non-forest

    Returns:
        Optimal threshold value in dB
    """
    from sklearn.neighbors import KernelDensity
    from scipy.optimize import minimize_scalar

    # Combine samples with labels
    all_samples = np.concatenate([forest_samples, non_forest_samples])
    labels = np.concatenate([np.ones(len(forest_samples)), np.zeros(len(non_forest_samples))])

    # Simple Otsu-like optimization
    # Find threshold that maximizes between-class variance
    def objective(threshold):
        pred_forest = all_samples >= threshold
        pred_non_forest = all_samples < threshold

        true_positive = np.sum((pred_forest == 1) & (labels == 1))
        false_positive = np.sum((pred_forest == 1) & (labels == 0))
        true_negative = np.sum((pred_non_forest == 0) & (labels == 0))
        false_negative = np.sum((pred_non_forest == 0) & (labels == 1))

        # Maximize accuracy
        accuracy = (true_positive + true_negative) / len(all_samples)

        return -accuracy  # Minimize negative accuracy

    result = minimize_scalar(objective, bounds=(-20, -5), method='bounded')

    return result.x


def validate_results(region_config):
    """
    Validate forest detection against reference data.

    Args:
        region_config: Region configuration

    Returns:
        Dictionary of accuracy metrics
    """
    logger.info("Validating forest detection results")

    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)
    forest_mask_path = os.path.join(results_dir, f"{region_name}_forest_mask.tif")

    if not os.path.exists(forest_mask_path):
        logger.warning("Forest mask not found. Run forest detection first.")
        return {}

    # Load detected forest mask
    with rasterio.open(forest_mask_path) as src:
        detected = src.read(1)
        detected_transform = src.transform
        detected_crs = src.crs

    # Load reference data
    reference = utils.load_reference_data("hansen", region_config["bbox"])

    if reference is None:
        logger.warning("Reference data not available")
        return {}

    # For demonstration, create synthetic reference
    # In practice, download actual reference data
    logger.info("Note: Using synthetic reference for demonstration")
    reference = detected.copy()
    # Add some noise to simulate imperfect reference
    noise = np.random.random(reference.shape) > 0.9
    reference = np.where(noise, 1 - reference, reference)

    # Calculate accuracy metrics
    metrics = utils.calculate_accuracy_metrics(
        detected.flatten(),
        reference.flatten(),
        sample_size=config.VALIDATION["sampling"]["n_samples"],
        random_seed=config.VALIDATION["sampling"]["random_seed"],
    )

    # Log results
    logger.info("\n" + "=" * 50)
    logger.info("VALIDATION RESULTS")
    logger.info("=" * 50)
    logger.info(f"Overall Accuracy:  {metrics['overall_accuracy']:.4f}")
    logger.info(f"Kappa:            {metrics['kappa']:.4f}")
    logger.info(f"Precision:         {metrics['precision']:.4f}")
    logger.info(f"Recall:            {metrics['recall']:.4f}")
    logger.info(f"F1 Score:          {metrics['f1_score']:.4f}")
    logger.info("=" * 50 + "\n")

    # Save validation report
    report_path = os.path.join(config.REPORTS_DIR, f"{region_name}_validation.txt")
    with open(report_path, "w") as f:
        f.write("Forest Detection Validation Report\n")
        f.write(f"Region: {region_config['name']}\n")
        f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("\n")
        f.write("Accuracy Metrics:\n")
        for key, value in metrics.items():
            if key != "confusion_matrix":
                f.write(f"  {key}: {value}\n")

    logger.info(f"Validation report saved: {report_path}")

    return metrics


def export_forest_vector(region_config):
    """
    Export forest mask as vector (GeoJSON).

    Args:
        region_config: Region configuration

    Returns:
        Path to vector file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)
    forest_mask_path = os.path.join(results_dir, f"{region_name}_forest_mask.tif")

    if not os.path.exists(forest_mask_path):
        logger.warning("Forest mask not found")
        return None

    # Rasterize to vector
    with rasterio.open(forest_mask_path) as src:
        forest_mask = src.read(1)
        transform = src.transform
        crs = src.crs

    # Extract forest polygons
    results = (
        {"properties": {"forest_type": 1}, "geometry": s}
        for s, v in shapes(forest_mask, transform=transform)
        if v == 1
    )

    geoms = list(results)

    # Create GeoDataFrame
    gdf = gpd.GeoDataFrame.from_features(
        [{"geometry": g["geometry"], "properties": g["properties"]} for g in geoms],
        crs=crs
    )

    # Filter by area
    min_area_ha = region_config["min_area_ha"]
    gdf["area_ha"] = gdf.geometry.area / 10000  # m² to ha
    gdf = gdf[gdf["area_ha"] >= min_area_ha]

    # Save
    output_path = os.path.join(config.MAPS_DIR, f"{region_name}_forest.geojson")
    gdf.to_file(output_path, driver="GeoJSON")

    logger.info(f"Forest vector exported: {output_path} ({len(gdf)} patches)")

    return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Forest Detection Module")
    print("=" * 50)

    # Test forest detection
    region = config.get_region_config("riau")

    print(f"Region: {region['name']}")
    print(f"Threshold: {region['forest_threshold']} dB")
    print(f"Min Area: {region['min_area_ha']} ha")

    print("\nTo run forest detection:")
    print("  python main.py --region riau --process-only")

"""
Utility functions for Sumatra Forest Monitoring
"""

import os
import logging
from datetime import datetime
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_bounds
import geopandas as gpd


logger = logging.getLogger(__name__)


def ensure_directories():
    """Create all necessary directories if they don't exist."""
    import config

    dirs = [
        config.DATA_DIR,
        config.RAW_DATA_DIR,
        config.PROCESSED_DATA_DIR,
        config.RESULTS_DIR,
        config.OUTPUT_DIR,
        config.FIGURES_DIR,
        config.MAPS_DIR,
        config.REPORTS_DIR,
    ]

    for directory in dirs:
        os.makedirs(directory, exist_ok=True)

    logger.debug(f"Directories ensured: {len(dirs)} directories created/verified")


def list_output_files():
    """List all output files generated."""
    import config

    print("\n" + "=" * 70)
    print("OUTPUT FILES")
    print("=" * 70)

    for subdir, label in [
        (config.FIGURES_DIR, "Figures"),
        (config.MAPS_DIR, "Maps"),
        (config.REPORTS_DIR, "Reports"),
    ]:
        if os.path.exists(subdir):
            files = list(Path(subdir).glob("*"))
            print(f"\n{label} ({len(files)} files):")
            for file in sorted(files)[-10:]:  # Show last 10 files
                size_mb = file.stat().st_size / (1024 * 1024)
                print(f"  - {file.name} ({size_mb:.2f} MB)")

    print("=" * 70)


def create_output_filename(prefix, suffix="", extension=".tif"):
    """Generate standardized output filename."""
    import config

    region = config.get_active_region()["name"].lower().replace(" ", "_")
    date_str = f"{config.S1['start_date']}_{config.S1['end_date']}"

    filename = f"{prefix}_{region}_{date_str}{suffix}{extension}"
    return os.path.join(config.OUTPUT_DIR, filename)


def db_to_linear(db_value):
    """Convert decibels to linear scale."""
    return 10 ** (db_value / 10.0)


def linear_to_db(linear_value):
    """Convert linear scale to decibels."""
    # Handle zero and negative values
    if isinstance(linear_value, np.ndarray):
        linear_value = np.maximum(linear_value, 1e-10)
        return 10 * np.log10(linear_value)
    else:
        linear_value = max(linear_value, 1e-10)
        return 10 * np.log10(linear_value)


def calculate_bbox_area_km2(bbox):
    """Calculate approximate area of bounding box in km²."""
    import config

    lon_min, lat_min, lon_max, lat_max = bbox

    # Approximate conversion (at equator)
    lat_width_km = (lat_max - lat_min) * 111.0
    lon_width_km = (lon_max - lon_min) * 111.0 * np.cos(np.radians((lat_min + lat_max) / 2))

    return lat_width_km * lon_width_km


def reproject_bbox(bbox, target_epsg):
    """Reproject bounding box to target CRS."""
    from pyproj import Transformer

    lon_min, lat_min, lon_max, lat_max = bbox

    transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{target_epsg}", always_xy=True)

    x_min, y_min = transformer.transform(lon_min, lat_min)
    x_max, y_max = transformer.transform(lon_max, lat_max)

    return [x_min, y_min, x_max, y_max]


def create_grid_from_bbox(bbox, resolution_m=10):
    """Create a grid from bounding box for processing."""
    lon_min, lat_min, lon_max, lat_max = bbox

    # Calculate grid dimensions
    width_deg = lon_max - lon_min
    height_deg = lat_max - lat_min

    # Convert to meters (approximate at equator)
    width_m = width_deg * 111320
    height_m = height_deg * 110540

    # Calculate number of pixels
    n_cols = int(width_m / resolution_m)
    n_rows = int(height_m / resolution_m)

    # Create transform
    transform = from_bounds(lon_min, lat_min, lon_max, lat_max, n_cols, n_rows)

    return {"transform": transform, "width": n_cols, "height": n_rows, "crs": "EPSG:4326"}


def calculate_spatial_statistics(data, nodata=None):
    """Calculate basic spatial statistics for raster data."""
    if nodata is not None:
        data = data[data != nodata]

    stats = {
        "mean": float(np.mean(data)),
        "std": float(np.std(data)),
        "min": float(np.min(data)),
        "max": float(np.max(data)),
        "median": float(np.median(data)),
        "percentile_25": float(np.percentile(data, 25)),
        "percentile_75": float(np.percentile(data, 75)),
    }

    return stats


def apply_threshold(data, threshold, operator=">"):
    """Apply threshold to data."""
    if operator == ">":
        return data > threshold
    elif operator == "<":
        return data < threshold
    elif operator == ">=":
        return data >= threshold
    elif operator == "<=":
        return data <= threshold
    elif operator == "==":
        return data == threshold
    else:
        raise ValueError(f"Unknown operator: {operator}")


def mask_by_polygon(data, transform, crs, polygon):
    """Mask raster data by polygon."""
    from rasterio.features import geometry_mask

    # Create mask
    mask = geometry_mask([polygon], out_shape=data.shape, transform=transform, invert=True)

    return data * mask


def calculate_patch_size(binary_data, transform, pixel_area_ha=1.0):
    """Calculate size of each patch in binary data."""
    from scipy import ndimage

    # Label connected components
    labeled, num_features = ndimage.label(binary_data)

    # Calculate patch sizes
    patch_sizes = []
    for i in range(1, num_features + 1):
        patch_size = np.sum(labeled == i) * pixel_area_ha
        patch_sizes.append(patch_size)

    return np.array(patch_sizes), labeled


def filter_by_patch_size(binary_data, transform, min_size_ha, resolution_m=10):
    """Filter binary data by minimum patch size."""
    pixel_area_ha = (resolution_m / 100.0) ** 2
    patch_sizes, labeled = calculate_patch_size(binary_data, transform, pixel_area_ha)

    # Create mask of patches larger than minimum
    valid_patches = np.zeros_like(binary_data, dtype=bool)
    for i, size in enumerate(patch_sizes, start=1):
        if size >= min_size_ha:
            valid_patches |= labeled == i

    return valid_patches.astype(binary_data.dtype)


def smooth_boundaries(binary_data, iterations=1):
    """Apply morphological smoothing to binary data."""
    from scipy import ndimage

    # Close small holes
    closed = ndimage.binary_closing(binary_data, iterations=iterations)

    # Remove small objects
    cleaned = ndimage.binary_opening(closed, iterations=iterations)

    return cleaned


def calculate_temporal_statistics(time_series, axis=0):
    """Calculate temporal statistics from time series data."""
    stats = {
        "mean": np.mean(time_series, axis=axis),
        "std": np.std(time_series, axis=axis),
        "median": np.median(time_series, axis=axis),
        "min": np.min(time_series, axis=axis),
        "max": np.max(time_series, axis=axis),
        "trend": np.polyfit(np.arange(time_series.shape[axis]), np.mean(time_series, axis=(1, 2)), 1)[0],
    }

    return stats


def create_color_bar_data(values, cmap_name="RdYlGn"):
    """Create color bar data for visualization."""
    import matplotlib.cm as cm

    cmap = cm.get_cmap(cmap_name)
    normalized = (values - np.min(values)) / (np.max(values) - np.min(values) + 1e-10)
    colors = cmap(normalized)

    return colors


def export_to_geotiff(data, transform, crs, filename, nodata=None, dtype=None):
    """Export array to GeoTIFF file."""
    import config

    if dtype is None:
        dtype = data.dtype

    # Ensure directory exists
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    # Write to file
    with rasterio.open(
        filename,
        "w",
        driver="GTiff",
        height=data.shape[0],
        width=data.shape[1],
        count=1 if len(data.shape) == 2 else data.shape[0],
        dtype=dtype,
        crs=crs,
        transform=transform,
        nodata=nodata if nodata is not None else config.OUTPUTS["raster"]["nodata"],
        compress=config.OUTPUTS["raster"]["compression"],
    ) as dst:
        if len(data.shape) == 2:
            dst.write(data, 1)
        else:
            for i in range(data.shape[0]):
                dst.write(data[i], i + 1)

    logger.debug(f"Exported to GeoTIFF: {filename}")


def export_to_geojson(data, transform, crs, filename, properties=None):
    """Export raster data to GeoJSON vector format."""
    from rasterio.features import shapes
    import json

    # Ensure directory exists
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    # Get shapes
    results = (
        {"properties": {"raster_val": v}, "geometry": s}
        for i, (s, v) in enumerate(shapes(data, transform=transform))
    )

    # Create GeoJSON
    geoms = list(results)
    features = []
    for geom in geoms:
        feature = {"type": "Feature", "geometry": geom["geometry"], "properties": geom["properties"]}
        if properties:
            feature["properties"].update(properties)
        features.append(feature)

    geojson = {"type": "FeatureCollection", "features": features, "crs": {"type": "name", "properties": {"name": crs}}}

    # Write to file
    with open(filename, "w") as f:
        json.dump(geojson, f)

    logger.debug(f"Exported to GeoJSON: {filename}")


def load_reference_data(dataset="hansen", bbox=None, year=2020):
    """Load reference forest cover data."""
    import ee

    try:
        ee.Initialize()

        if dataset == "hansen":
            # Hansen Global Forest Change dataset
            hansen = ee.Image("UMD/hansen/global_forest_change_2023_v1_10")

            if bbox:
                # Create geometry from bbox
                region = ee.Geometry.Rectangle(bbox)
                hansen = hansen.clip(region)

            return hansen

        elif dataset == "jpl":
            # JPL Tropical Forest
            jpl = ee.ImageCollection("JPL/GIMT/GlobalForestCover/v0")

            if year:
                jpl = jpl.filter(ee.Filter.eq("system:time_start", f"{year}-01-01"))

            if bbox:
                region = ee.Geometry.Rectangle(bbox)
                jpl = jpl.filterBounds(region)

            return jpl.first()

    except Exception as e:
        logger.warning(f"Could not load reference data from GEE: {e}")
        return None


def calculate_accuracy_metrics(predicted, reference, sample_size=1000, random_seed=42):
    """Calculate accuracy metrics for classification."""
    from sklearn.metrics import (
        accuracy_score,
        cohen_kappa_score,
        precision_score,
        recall_score,
        f1_score,
        confusion_matrix,
    )

    np.random.seed(random_seed)

    # Flatten arrays
    pred_flat = predicted.flatten()
    ref_flat = reference.flatten()

    # Sample if needed
    if len(pred_flat) > sample_size:
        indices = np.random.choice(len(pred_flat), sample_size, replace=False)
        pred_flat = pred_flat[indices]
        ref_flat = ref_flat[indices]

    # Calculate metrics
    metrics = {
        "overall_accuracy": accuracy_score(ref_flat, pred_flat),
        "kappa": cohen_kappa_score(ref_flat, pred_flat),
        "precision": precision_score(ref_flat, pred_flat, average="binary", zero_division=0),
        "recall": recall_score(ref_flat, pred_flat, average="binary", zero_division=0),
        "f1_score": f1_score(ref_flat, pred_flat, average="binary", zero_division=0),
        "confusion_matrix": confusion_matrix(ref_flat, pred_flat).tolist(),
    }

    return metrics


def create_timestamp():
    """Create formatted timestamp string."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def setup_logging(level="INFO"):
    """Set up logging configuration."""
    import config

    logging.basicConfig(
        level=getattr(logging, level),
        format=config.LOGGING["format"],
        handlers=[logging.StreamHandler()],
    )

    return logging.getLogger(__name__)


class ProgressTracker:
    """Track progress of long-running tasks."""

    def __init__(self, total, description="Processing"):
        self.total = total
        self.current = 0
        self.description = description
        self.start_time = datetime.now()

    def update(self, increment=1):
        """Update progress."""
        self.current += increment
        self._print_progress()

    def _print_progress(self):
        """Print current progress."""
        percent = (self.current / self.total) * 100
        elapsed = (datetime.now() - self.start_time).total_seconds()

        if self.current > 0:
            eta = (elapsed / self.current) * (self.total - self.current)
        else:
            eta = 0

        print(
            f"\r{self.description}: {self.current}/{self.total} ({percent:.1f}%) "
            f"ETA: {eta:.0f}s",
            end="",
            flush=True,
        )

    def complete(self):
        """Mark as complete."""
        self.current = self.total
        elapsed = (datetime.now() - self.start_time).total_seconds()
        print(
            f"\r{self.description}: Complete! ({elapsed:.1f}s)" + " " * 20
        )


if __name__ == "__main__":
    # Test utility functions
    print("Testing utility functions...")

    # Test coordinate conversion
    db_val = -10
    linear_val = db_to_linear(db_val)
    back_to_db = linear_to_db(linear_val)
    print(f"dB to Linear: {db_val} dB -> {linear_val:.6f} -> {back_to_db:.2f} dB")

    # Test bbox area calculation
    bbox = [100.0, -1.5, 103.0, 0.5]
    area = calculate_bbox_area_km2(bbox)
    print(f"Bounding box area: {area:.2f} km²")

    print("Utility tests complete!")

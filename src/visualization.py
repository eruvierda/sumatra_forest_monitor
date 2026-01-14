"""
Visualization Module
Create maps, plots, and reports for forest monitoring results
"""

import os
import logging
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap
import seaborn as sns
import rasterio
import geopandas as gpd
import folium
import pandas as pd

import config
from . import utils

logger = logging.getLogger(__name__)


def create_all_outputs(region_config):
    """
    Create all visualization outputs.

    Args:
        region_config: Region configuration

    Returns:
        List of generated file paths
    """
    logger.info("Creating visualizations")
    utils.ensure_directories()

    output_files = []

    # Create forest cover map
    forest_map = create_forest_cover_map(region_config)
    if forest_map:
        output_files.append(forest_map)

    # Create deforestation map
    deforest_map = create_deforestation_map(region_config)
    if deforest_map:
        output_files.append(deforest_map)

    # Create backscatter composite
    composite_map = create_backscatter_composite(region_config)
    if composite_map:
        output_files.append(composite_map)

    # Create interactive map
    interactive_map = create_interactive_map(region_config)
    if interactive_map:
        output_files.append(interactive_map)

    # Create time series plot
    timeseries_plot = create_timeseries_plot(region_config)
    if timeseries_plot:
        output_files.append(timeseries_plot)

    # Create summary report
    report = create_summary_report(region_config)
    if report:
        output_files.append(report)

    # Create KMZ for Google Earth
    kmz_file = create_google_earth_output(region_config)
    if kmz_file:
        output_files.append(kmz_file)

    logger.info(f"Generated {len(output_files)} visualization outputs")

    return output_files


def create_forest_cover_map(region_config):
    """
    Create forest cover map visualization.

    Args:
        region_config: Region configuration

    Returns:
        Path to output file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)
    forest_mask_path = os.path.join(results_dir, f"{region_name}_forest_mask.tif")

    if not os.path.exists(forest_mask_path):
        logger.warning("Forest mask not found")
        return None

    # Read data
    with rasterio.open(forest_mask_path) as src:
        forest_data = src.read(1)
        bounds = src.bounds
        crs = src.crs

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 10))

    # Define colors
    colors = {
        0: config.VISUALIZATION["colors"]["non_forest"],
        1: config.VISUALIZATION["colors"]["forest"],
    }

    # Create colormap
    cmap = ListedColormap([colors[0], colors[1]])

    # Plot forest mask
    im = ax.imshow(
        forest_data,
        cmap=cmap,
        extent=[bounds.left, bounds.right, bounds.bottom, bounds.top],
        vmin=0,
        vmax=1,
    )

    # Add legend
    patches = [
        mpatches.Patch(color=colors[1], label="Forest"),
        mpatches.Patch(color=colors[0], label="Non-Forest"),
    ]
    ax.legend(handles=patches, loc="upper right")

    # Formatting
    ax.set_title(f"Forest Cover - {region_config['name']}", fontsize=16, fontweight="bold")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")

    # Add scale bar
    add_scale_bar(ax, bounds, crs)

    # Save
    output_path = os.path.join(
        config.FIGURES_DIR,
        f"{region_name}_forest_cover.png"
    )
    plt.savefig(output_path, dpi=config.VISUALIZATION["figure"]["dpi"], bbox_inches="tight")
    plt.close()

    logger.info(f"Forest cover map saved: {output_path}")
    return output_path


def create_deforestation_map(region_config):
    """
    Create deforestation map visualization.

    Args:
        region_config: Region configuration

    Returns:
        Path to output file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)

    # Look for cumulative deforestation map
    deforest_path = os.path.join(results_dir, f"{region_name}_deforestation_cumulative.tif")

    if not os.path.exists(deforest_path):
        logger.warning("Deforestation map not found")
        return None

    # Read data
    with rasterio.open(deforest_path) as src:
        deforest_data = src.read(1)
        bounds = src.bounds
        crs = src.crs

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 10))

    # Plot with transparency
    ax.imshow(
        deforest_data,
        cmap=config.VISUALIZATION["colormaps"]["deforestation"],
        extent=[bounds.left, bounds.right, bounds.bottom, bounds.top],
        vmin=0,
        vmax=1,
        alpha=0.7,
    )

    # Add basemap (simplified - use contextily in production)
    # add_basemap(ax, crs, source=config.VISUALIZATION["map"]["basemap"])

    # Formatting
    ax.set_title(
        f"Cumulative Deforestation - {region_config['name']}",
        fontsize=16,
        fontweight="bold"
    )
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")

    # Add colorbar
    cbar = plt.colorbar(ax.images[0], ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Deforestation", rotation=270, labelpad=20)

    # Add scale bar
    add_scale_bar(ax, bounds, crs)

    # Save
    output_path = os.path.join(
        config.FIGURES_DIR,
        f"{region_name}_deforestation_map.png"
    )
    plt.savefig(output_path, dpi=config.VISUALIZATION["figure"]["dpi"], bbox_inches="tight")
    plt.close()

    logger.info(f"Deforestation map saved: {output_path}")
    return output_path


def create_backscatter_composite(region_config):
    """
    Create SAR backscatter composite visualization.

    Args:
        region_config: Region configuration

    Returns:
        Path to output file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    processed_dir = os.path.join(config.PROCESSED_DATA_DIR, region_name)

    # Find processed files
    sar_files = list(Path(processed_dir).glob("*_preprocessed.tif"))

    if len(sar_files) == 0:
        logger.warning("No processed SAR files found")
        return None

    # Calculate mean backscatter
    mean_backscatter = None

    for file_path in sar_files[:10]:  # Use first 10 for visualization
        with rasterio.open(file_path) as src:
            data = src.read(1)
            bounds = src.bounds
            crs = src.crs

            if mean_backscatter is None:
                mean_backscatter = data.astype(np.float32)
            else:
                mean_backscatter += data.astype(np.float32)

    mean_backscatter /= min(10, len(sar_files))

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 10))

    # Plot backscatter
    im = ax.imshow(
        mean_backscatter,
        cmap=config.VISUALIZATION["colormaps"]["backscatter"],
        extent=[bounds.left, bounds.right, bounds.bottom, bounds.top],
        vmin=-25,
        vmax=-5,
    )

    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Backscatter (dB)", rotation=270, labelpad=20)

    # Formatting
    ax.set_title(
        f"SAR Backscatter Composite - {region_config['name']}",
        fontsize=16,
        fontweight="bold"
    )
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")

    # Add scale bar
    add_scale_bar(ax, bounds, crs)

    # Save
    output_path = os.path.join(
        config.FIGURES_DIR,
        f"{region_name}_backscatter_composite.png"
    )
    plt.savefig(output_path, dpi=config.VISUALIZATION["figure"]["dpi"], bbox_inches="tight")
    plt.close()

    logger.info(f"Backscatter composite saved: {output_path}")
    return output_path


def create_interactive_map(region_config):
    """
    Create interactive web map using folium.

    Args:
        region_config: Region configuration

    Returns:
        Path to output HTML file
    """
    region_name = region_config["name"].lower().replace(" ", "_")
    results_dir = os.path.join(config.RESULTS_DIR, region_name)
    maps_dir = config.MAPS_DIR

    # Calculate center point
    bbox = region_config["bbox"]
    center_lat = (bbox[1] + bbox[3]) / 2
    center_lon = (bbox[0] + bbox[2]) / 2

    # Create map
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=config.VISUALIZATION["map"]["zoom_level"],
        tiles=config.VISUALIZATION["map"]["basemap"]
    )

    # Add forest layer if available
    forest_geojson = os.path.join(maps_dir, f"{region_name}_forest.geojson")
    if os.path.exists(forest_geojson):
        forest_gdf = gpd.read_file(forest_geojson)

        folium.GeoJson(
            forest_gdf,
            name="Forest Cover",
            style_function=lambda x: {
                "fillColor": config.VISUALIZATION["colors"]["forest"],
                "color": "black",
                "weight": 1,
                "fillOpacity": 0.5,
            },
            tooltip=folium.GeoJsonTooltip(fields=["area_ha"]),
        ).add_to(m)

    # Add deforestation layer if available
    deforest_geojson = os.path.join(maps_dir, f"{region_name}_deforestation.geojson")
    if os.path.exists(deforest_geojson):
        deforest_gdf = gpd.read_file(deforest_geojson)

        folium.GeoJson(
            deforest_gdf,
            name="Deforestation",
            style_function=lambda x: {
                "fillColor": config.VISUALIZATION["colors"]["deforestation"],
                "color": "black",
                "weight": 1,
                "fillOpacity": 0.7,
            },
            tooltip=folium.GeoJsonTooltip(fields=["area_ha", "area_km2"]),
        ).add_to(m)

    # Add layer control
    folium.LayerControl().add_to(m)

    # Add bounding box rectangle
    folium.Rectangle(
        bounds=[[bbox[1], bbox[0]], [bbox[3], bbox[2]]],
        color="red",
        fill=False,
        popup=region_config["name"]
    ).add_to(m)

    # Save
    output_path = os.path.join(maps_dir, f"{region_name}_interactive_map.html")
    m.save(output_path)

    logger.info(f"Interactive map saved: {output_path}")
    return output_path


def create_timeseries_plot(region_config):
    """
    Create deforestation time series plot.

    Args:
        region_config: Region configuration

    Returns:
        Path to output file
    """
    region_name = region_config["name"].lower().replace(" ", "_")

    # Load time series data
    csv_path = os.path.join(config.REPORTS_DIR, f"{region_name}_deforestation_timeseries.csv")

    if not os.path.exists(csv_path):
        logger.warning("Time series CSV not found")
        return None

    df = pd.read_csv(csv_path)

    if len(df) == 0:
        logger.warning("No time series data")
        return None

    # Create figure
    fig, axes = plt.subplots(2, 1, figsize=(12, 10))

    # Plot 1: Annual deforestation area
    axes[0].bar(df["year"], df["deforested_area_ha"], color=config.VISUALIZATION["colors"]["deforestation"])
    axes[0].set_title("Annual Deforestation Area", fontsize=14, fontweight="bold")
    axes[0].set_xlabel("Year")
    axes[0].set_ylabel("Area (hectares)")
    axes[0].grid(True, alpha=0.3)

    # Plot 2: Cumulative deforestation
    df["cumulative_ha"] = df["deforested_area_ha"].cumsum()
    axes[1].plot(df["year"], df["cumulative_ha"], marker="o", color="red", linewidth=2)
    axes[1].fill_between(df["year"], df["cumulative_ha"], alpha=0.3, color="red")
    axes[1].set_title("Cumulative Deforestation", fontsize=14, fontweight="bold")
    axes[1].set_xlabel("Year")
    axes[1].set_ylabel("Cumulative Area (hectares)")
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()

    # Save
    output_path = os.path.join(
        config.FIGURES_DIR,
        f"{region_name}_timeseries.png"
    )
    plt.savefig(output_path, dpi=config.VISUALIZATION["figure"]["dpi"], bbox_inches="tight")
    plt.close()

    logger.info(f"Time series plot saved: {output_path}")
    return output_path


def create_summary_report(region_config):
    """
    Create summary report in PDF format.

    Args:
        region_config: Region configuration

    Returns:
        Path to output file
    """
    region_name = region_config["name"].lower().replace(" ", "_")

    # Create text report (PDF requires additional dependencies)
    report_lines = [
        "=" * 70,
        "SUMATRA FOREST MONITORING - SUMMARY REPORT",
        "=" * 70,
        "",
        f"Region:        {region_config['name']}",
        f"Description:   {region_config['description']}",
        f"Bounding Box:  {region_config['bbox']}",
        f"Date Generated: {utils.create_timestamp()}",
        "",
        "=" * 70,
        "FOREST COVER SUMMARY",
        "=" * 70,
        "",
    ]

    # Add forest statistics if available
    forest_mask_path = os.path.join(
        config.RESULTS_DIR,
        region_name,
        f"{region_name}_forest_mask.tif"
    )

    if os.path.exists(forest_mask_path):
        with rasterio.open(forest_mask_path) as src:
            forest_data = src.read(1)
            total_pixels = forest_data.size
            forest_pixels = np.sum(forest_data == 1)
            pixel_area_km2 = (src.res[0] / 1000) ** 2

        forest_area = forest_pixels * pixel_area_km2
        total_area = total_pixels * pixel_area_km2
        forest_percent = (forest_pixels / total_pixels) * 100

        report_lines.extend([
            f"Total Area:       {total_area:.2f} km²",
            f"Forest Area:      {forest_area:.2f} km²",
            f"Forest Cover:     {forest_percent:.2f}%",
            "",
        ])

    # Add deforestation statistics if available
    csv_path = os.path.join(config.REPORTS_DIR, f"{region_name}_deforestation_timeseries.csv")

    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)

        report_lines.extend([
            "=" * 70,
            "DEFORESTATION SUMMARY",
            "=" * 70,
            "",
        ])

        for _, row in df.iterrows():
            report_lines.append(
                f"Year {row['year']}: {row['deforested_area_ha']:.2f} ha "
                f"({row['deforested_area_km2']:.2f} km²)"
            )

        if len(df) > 0:
            total_deforest = df["deforested_area_ha"].sum()
            report_lines.extend([
                "",
                f"Total Deforestation: {total_deforest:.2f} ha",
                "",
            ])

    report_lines.extend([
        "=" * 70,
        "END OF REPORT",
        "=" * 70,
    ])

    # Save report
    output_path = os.path.join(
        config.REPORTS_DIR,
        f"{region_name}_summary_report.txt"
    )

    with open(output_path, "w") as f:
        f.write("\n".join(report_lines))

    logger.info(f"Summary report saved: {output_path}")
    return output_path


def create_google_earth_output(region_config):
    """
    Create KMZ output for Google Earth.

    Args:
        region_config: Region configuration

    Returns:
        Path to output file
    """
    try:
        from pykml import factory
        from lxml import etree
    except ImportError:
        logger.warning("pykml not installed. Skip KMZ creation.")
        logger.info("Install with: pip install pykml")
        return None

    region_name = region_config["name"].lower().replace(" ", "_")
    maps_dir = config.MAPS_DIR

    # Check for GeoJSON files
    forest_geojson = os.path.join(maps_dir, f"{region_name}_forest.geojson")
    deforest_geojson = os.path.join(maps_dir, f"{region_name}_deforestation.geojson")

    if not os.path.exists(forest_geojson) and not os.path.exists(deforest_geojson):
        logger.warning("No GeoJSON files found for KMZ creation")
        return None

    # For simplicity, save note to convert manually
    output_path = os.path.join(maps_dir, f"{region_name}_google_earth_note.txt")

    with open(output_path, "w") as f:
        f.write(f"Google Earth Output for {region_config['name']}\n")
        f.write("\n")
        f.write("To view in Google Earth:\n")
        f.write("1. Open Google Earth\n")
        f.write("2. File > Import\n")
        f.write(f"3. Select: {forest_geojson}\n")
        f.write(f"4. Select: {deforest_geojson}\n")

    logger.info(f"Google Earth note saved: {output_path}")
    return output_path


def add_scale_bar(ax, bounds, crs, length_km=10):
    """
    Add scale bar to map.

    Args:
        ax: Matplotlib axis
        bounds: Raster bounds
        crs: Coordinate reference system
        length_km: Scale bar length in km
    """
    # Calculate position (lower left)
    x_pos = bounds.left + (bounds.right - bounds.left) * 0.1
    y_pos = bounds.bottom + (bounds.top - bounds.bottom) * 0.1

    # Draw scale bar
    ax.plot(
        [x_pos, x_pos + length_km * 0.01],  # Approximate conversion
        [y_pos, y_pos],
        "k-",
        linewidth=3
    )

    ax.plot(
        [x_pos, x_pos],
        [y_pos, y_pos + (bounds.top - bounds.bottom) * 0.01],
        "k-",
        linewidth=3
    )

    ax.plot(
        [x_pos + length_km * 0.01, x_pos + length_km * 0.01],
        [y_pos, y_pos + (bounds.top - bounds.bottom) * 0.01],
        "k-",
        linewidth=3
    )

    # Add label
    ax.text(
        x_pos + length_km * 0.005,
        y_pos - (bounds.top - bounds.bottom) * 0.02,
        f"{length_km} km",
        ha="center",
        fontsize=10
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Visualization Module")
    print("=" * 50)

    region = config.get_region_config("riau")

    print(f"Region: {region['name']}")
    print("\nTo create visualizations:")
    print("  python main.py --region riau --visualize-only")

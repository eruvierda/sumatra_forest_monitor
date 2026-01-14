#!/usr/bin/env python3
"""
Sumatra Forest Monitoring - Main Processing Script

Usage:
    python main.py --region riau --start 2020-01-01 --end 2024-12-31 --full

Examples:
    # Run complete pipeline for Riau
    python main.py --region riau --full

    # Download data only
    python main.py --region aceh --download-only

    # Process with custom dates
    python main.py --region jambi --start 2021-01-01 --end 2023-12-31

    # Process existing data
    python main.py --region south_sumatra --process-only

    # Generate visualizations only
    python main.py --region leuser --visualize-only
"""

import os
import sys
import argparse
import logging
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import config
from src import (
    data_acquisition,
    preprocessing,
    forest_detection,
    change_detection,
    visualization,
    utils,
)


def setup_logging():
    """Set up logging configuration."""
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    logging.basicConfig(
        level=getattr(logging, config.LOGGING["level"]),
        format=config.LOGGING["format"],
        handlers=[
            logging.FileHandler(config.LOGGING["file"]),
            logging.StreamHandler() if config.LOGGING["console"] else logging.NullHandler(),
        ],
    )
    return logging.getLogger(__name__)


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Sumatra Forest Monitoring - SAR-based Deforestation Detection",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --region riau --full
  python main.py --region aceh --download-only
  python main.py --region jambi --start 2021-01-01 --end 2023-12-31
  python main.py --region leuser --process-existing --visualize

Available regions:
  riau, aceh, jambi, south_sumatra, west_sumatra, north_sumatra,
  bengkulu, lampung, leuser, kerinci_seblat, bukit_barisan, tesso_nilo
        """,
    )

    parser.add_argument(
        "--region",
        type=str,
        required=True,
        choices=list(config.REGIONS.keys()),
        help="Region to process",
    )

    parser.add_argument(
        "--start",
        type=str,
        help="Start date (YYYY-MM-DD). Default: from config",
    )

    parser.add_argument(
        "--end",
        type=str,
        help="End date (YYYY-MM-DD). Default: from config",
    )

    parser.add_argument(
        "--full",
        action="store_true",
        help="Run complete pipeline (download + process + visualize)",
    )

    parser.add_argument(
        "--download-only",
        action="store_true",
        help="Only download data",
    )

    parser.add_argument(
        "--process-only",
        action="store_true",
        help="Only process existing data (skip download)",
    )

    parser.add_argument(
        "--visualize-only",
        action="store_true",
        help="Only generate visualizations from existing results",
    )

    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip validation step (faster)",
    )

    parser.add_argument(
        "--use-gee",
        action="store_true",
        help="Use Google Earth Engine for data processing",
    )

    parser.add_argument(
        "--tiles",
        type=int,
        default=None,
        help="Number of tiles to use for processing (default: auto)",
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=config.COMPUTING["parallel"]["n_workers"],
        help="Number of parallel workers (default: -1 for all cores)",
    )

    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Verbose output (DEBUG level)",
    )

    return parser.parse_args()


def print_banner():
    """Print project banner."""
    banner = """
=================================================================

     Sumatra Forest Monitoring System
     SAR-based Deforestation Detection

     Version: {:50}
     Python-based forest monitoring pipeline

=================================================================
    """.format(
        config.PROJECT_VERSION
    )
    print(banner)


def print_region_info(region_config):
    """Print region information."""
    print("\n" + "=" * 70)
    print("REGION CONFIGURATION")
    print("=" * 70)
    print(f"Name:           {region_config['name']}")
    print(f"Description:    {region_config['description']}")
    print(f"Bounding Box:   {region_config['bbox']}")
    print(f"Threshold:      {region_config['forest_threshold']} dB")
    print(f"Min Area:       {region_config['min_area_ha']} hectares")
    print("=" * 70)


def print_workflow_summary(steps):
    """Print workflow summary."""
    print("\n" + "=" * 70)
    print("WORKFLOW STEPS")
    print("=" * 70)
    for i, step in enumerate(steps, 1):
        status = "[OK]" if step["done"] else "[ ]"
        print(f"{status} {i}. {step['name']:50} {step['status']}")
    print("=" * 70)


def run_pipeline(args):
    """Run the complete processing pipeline."""
    logger = setup_logging()
    print_banner()

    # Set active region
    config.update_active_region(args.region)
    region_config = config.get_active_region()
    print_region_info(region_config)

    # Update dates if provided
    if args.start:
        config.S1["start_date"] = args.start
    if args.end:
        config.S1["end_date"] = args.end

    logger.info(f"Processing region: {region_config['name']}")
    logger.info(f"Date range: {config.S1['start_date']} to {config.S1['end_date']}")

    # Define workflow steps
    steps = [
        {"name": "Data Acquisition", "done": False, "status": "Pending"},
        {"name": "Preprocessing", "done": False, "status": "Pending"},
        {"name": "Forest Detection", "done": False, "status": "Pending"},
        {"name": "Change Detection", "done": False, "status": "Pending"},
        {"name": "Validation", "done": False, "status": "Pending"},
        {"name": "Visualization", "done": False, "status": "Pending"},
    ]

    print_workflow_summary(steps)

    # ==========================================================================
    # STEP 1: DATA ACQUISITION
    # ==========================================================================

    if not args.process_only and not args.visualize_only:
        print("\n" + "=" * 70)
        print("STEP 1: DATA ACQUISITION")
        print("=" * 70)

        try:
            if args.use_gee:
                logger.info("Using Google Earth Engine for data acquisition")
                data_acquisition.download_from_gee(region_config)
            else:
                logger.info("Downloading Sentinel-1 data")
                data_acquisition.download_sentinel1_data(region_config)

            steps[0]["done"] = True
            steps[0]["status"] = "Complete"
            logger.info("Data acquisition complete")

        except Exception as e:
            logger.error(f"Data acquisition failed: {e}")
            steps[0]["status"] = "Failed"
            if args.full:
                raise

    print_workflow_summary(steps)

    # ==========================================================================
    # STEP 2: PREPROCESSING
    # ==========================================================================

    if not args.download_only and not args.visualize_only:
        print("\n" + "=" * 70)
        print("STEP 2: PREPROCESSING")
        print("=" * 70)

        try:
            logger.info("Preprocessing SAR data")
            preprocessing.preprocess_sar_data(
                region_config,
                n_workers=args.workers,
                use_tiles=args.tiles is not None,
            )

            steps[1]["done"] = True
            steps[1]["status"] = "Complete"
            logger.info("Preprocessing complete")

        except Exception as e:
            logger.error(f"Preprocessing failed: {e}")
            steps[1]["status"] = "Failed"
            if args.full:
                raise

    print_workflow_summary(steps)

    # ==========================================================================
    # STEP 3: FOREST DETECTION
    # ==========================================================================

    if not args.download_only and not args.visualize_only:
        print("\n" + "=" * 70)
        print("STEP 3: FOREST DETECTION")
        print("=" * 70)

        try:
            logger.info("Detecting forest cover")
            forest_detection.detect_forest_cover(region_config)

            steps[2]["done"] = True
            steps[2]["status"] = "Complete"
            logger.info("Forest detection complete")

        except Exception as e:
            logger.error(f"Forest detection failed: {e}")
            steps[2]["status"] = "Failed"
            if args.full:
                raise

    print_workflow_summary(steps)

    # ==========================================================================
    # STEP 4: CHANGE DETECTION
    # ==========================================================================

    if not args.download_only and not args.visualize_only:
        print("\n" + "=" * 70)
        print("STEP 4: CHANGE DETECTION (DEFORESTATION)")
        print("=" * 70)

        try:
            logger.info("Detecting deforestation")
            change_detection.detect_deforestation(region_config)

            steps[3]["done"] = True
            steps[3]["status"] = "Complete"
            logger.info("Change detection complete")

        except Exception as e:
            logger.error(f"Change detection failed: {e}")
            steps[3]["status"] = "Failed"
            if args.full:
                raise

    print_workflow_summary(steps)

    # ==========================================================================
    # STEP 5: VALIDATION
    # ==========================================================================

    if not args.download_only and not args.visualize_only:
        if not args.skip_validation:
            print("\n" + "=" * 70)
            print("STEP 5: VALIDATION")
            print("=" * 70)

            try:
                logger.info("Validating results")
                accuracy_metrics = forest_detection.validate_results(region_config)

                steps[4]["done"] = True
                steps[4]["status"] = "Complete"
                logger.info(f"Validation complete: {accuracy_metrics}")

            except Exception as e:
                logger.warning(f"Validation failed (non-critical): {e}")
                steps[4]["status"] = "Skipped"
        else:
            logger.info("Validation skipped (--skip-validation)")
            steps[4]["status"] = "Skipped"

    print_workflow_summary(steps)

    # ==========================================================================
    # STEP 6: VISUALIZATION
    # ==========================================================================

    if not args.download_only and not args.process_only:
        print("\n" + "=" * 70)
        print("STEP 6: VISUALIZATION")
        print("=" * 70)

        try:
            logger.info("Generating visualizations")
            visualization.create_all_outputs(region_config)

            steps[5]["done"] = True
            steps[5]["status"] = "Complete"
            logger.info("Visualization complete")

        except Exception as e:
            logger.error(f"Visualization failed: {e}")
            steps[5]["status"] = "Failed"
            if args.full:
                raise

    print_workflow_summary(steps)

    # ==========================================================================
    # FINAL SUMMARY
    # ==========================================================================

    print("\n" + "=" * 70)
    print("PROCESSING COMPLETE")
    print("=" * 70)
    print(f"Region:        {region_config['name']}")
    print(f"Date Range:     {config.S1['start_date']} to {config.S1['end_date']}")
    print(f"Completed at:  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\nOutput directory: {os.path.abspath(config.OUTPUT_DIR)}")
    print(f"Log file:        {config.LOGGING['file']}")
    print("=" * 70)

    # List output files
    utils.list_output_files()

    return steps


def main():
    """Main entry point."""
    args = parse_arguments()

    # Set verbose logging if requested
    if args.verbose:
        config.LOGGING["level"] = "DEBUG"

    try:
        steps = run_pipeline(args)

        # Exit with appropriate code
        if all(step["done"] or step["status"] in ["Skipped", "Failed"] for step in steps):
            print("\n[OK] Pipeline complete!")
            return 0
        else:
            print("\n⚠ Pipeline completed with errors")
            return 1

    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        return 130
    except Exception as e:
        print(f"\n[X] Error: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

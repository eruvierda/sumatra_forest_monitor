"""
Unit tests for forest detection algorithms
"""

import unittest
import numpy as np
from unittest.mock import patch, MagicMock


class TestForestDetection(unittest.TestCase):
    """Test forest detection functions."""

    def setUp(self):
        """Set up test fixtures."""
        # Create synthetic SAR backscatter data
        np.random.seed(42)

        # Create 100x100 test image
        self.test_data = np.random.randn(100, 100) * 2 - 12  # Mean -12 dB, std 2 dB

        # Add "forest" area (higher backscatter)
        self.test_data[20:80, 20:80] = np.random.randn(60, 60) * 1.5 - 10  # Mean -10 dB

        # Create forest mask (ground truth)
        self.forest_mask = np.zeros((100, 100), dtype=np.uint8)
        self.forest_mask[20:80, 20:80] = 1

    def test_db_conversion(self):
        """Test dB to linear conversion."""
        import sys
        sys.path.insert(0, "../src")
        from utils import db_to_linear, linear_to_db

        # Test conversion
        db_value = -10.0
        linear = db_to_linear(db_value)
        back_to_db = linear_to_db(linear)

        self.assertAlmostEqual(db_value, back_to_db, places=5)

    def test_threshold_detection(self):
        """Test forest detection using threshold."""
        threshold = -11.0

        # Apply threshold
        detected = self.test_data > threshold

        # Compare with ground truth
        # Forest pixels should be mostly detected
        forest_area = self.forest_mask[20:80, 20:80]
        detected_forest = detected[20:80, 20:80]

        # Should detect most forest pixels
        forest_accuracy = np.sum(detected_forest) / forest_area.size
        self.assertGreater(forest_accuracy, 0.7)

    def test_speckle_filter(self):
        """Test speckle filtering."""
        import sys
        sys.path.insert(0, "../src")
        from preprocessing import apply_speckle_filter

        # Apply filter
        filtered = apply_speckle_filter(self.test_data, size=5)

        # Filtered data should be smoother
        original_std = np.std(self.test_data)
        filtered_std = np.std(filtered)

        self.assertLess(filtered_std, original_std)

    def test_temporal_statistics(self):
        """Test temporal statistics calculation."""
        # Create time series (10 time steps)
        time_series = np.random.randn(10, 100, 100) * 2 - 12

        # Add persistent forest area
        time_series[:, 20:80, 20:80] = np.random.randn(10, 60, 60) * 1 - 10

        # Calculate statistics
        mean = np.mean(time_series, axis=0)
        std = np.std(time_series, axis=0)

        # Forest should have higher mean
        forest_mean = np.mean(mean[20:80, 20:80])
        non_forest_mean = np.mean(mean)

        self.assertGreater(forest_mean, non_forest_mean)


class TestChangeDetection(unittest.TestCase):
    """Test change detection functions."""

    def setUp(self):
        """Set up test fixtures."""
        np.random.seed(42)

        # Create baseline data
        self.baseline = np.random.randn(100, 100) * 2 - 12
        self.baseline[20:80, 20:80] = np.random.randn(60, 60) * 1 - 10

        # Create change data (deforestation event)
        self.change = self.baseline.copy()
        # Simulate deforestation in part of forest
        self.change[40:60, 40:60] = np.random.randn(20, 20) * 2 - 16  # Much lower

    def test_change_detection(self):
        """Test change detection algorithm."""
        threshold = -2.0

        # Calculate difference
        difference = self.change - self.baseline

        # Detect change
        change_detected = difference < threshold

        # Should detect change in deforested area
        deforested_area = change_detected[40:60, 40:60]
        detected_pixels = np.sum(deforested_area)

        self.assertGreater(detected_pixels, 100)  # At least 100 pixels

    def test_persistence_filtering(self):
        """Test temporal persistence requirement."""
        # Create multiple time points
        time_series = []
        for i in range(5):
            data = self.baseline.copy()
            if i >= 2:  # Change starts at time 2
                data[45:55, 45:55] = np.random.randn(10, 10) * 2 - 16
            time_series.append(data)

        # Detect changes
        changes = []
        for data in time_series:
            diff = data - self.baseline
            change = diff < -2.0
            changes.append(change)

        # Apply persistence (need change in 2+ consecutive)
        persistence_mask = np.sum(changes[2:], axis=0) >= 2

        # Should have some persistent changes
        self.assertGreater(np.sum(persistence_mask), 0)


def run_tests():
    """Run all tests."""
    unittest.main(argv=[""], verbosity=2, exit=False)


if __name__ == "__main__":
    print("Running Forest Detection Tests")
    print("=" * 50)

    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add tests
    suite.addTests(loader.loadTestsFromTestCase(TestForestDetection))
    suite.addTests(loader.loadTestsFromTestCase(TestChangeDetection))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print("\n" + "=" * 50)
    print("TEST SUMMARY")
    print("=" * 50)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")

    return result.wasSuccessful()

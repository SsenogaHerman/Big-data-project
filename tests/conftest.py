"""
Pytest configuration and shared fixtures for the test suite
"""

import pytest
from pathlib import Path
import tempfile
import shutil


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def sample_data_dir():
    """Path to sample test data fixtures"""
    return Path(__file__).parent / "fixtures"


# Configure Hypothesis for property-based tests
from hypothesis import settings, Verbosity

# Default profile: 100 iterations minimum
settings.register_profile("default", max_examples=100, verbosity=Verbosity.normal)

# Extended profile for thorough testing: 1000 iterations
settings.register_profile("extended", max_examples=1000, verbosity=Verbosity.verbose)

# CI profile: faster for continuous integration
settings.register_profile("ci", max_examples=50, verbosity=Verbosity.normal)

# Load default profile
settings.load_profile("default")

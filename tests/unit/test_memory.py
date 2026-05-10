"""Unit tests for memory management utilities.

Tests the check_memory_usage function for proper memory monitoring,
warning logging, garbage collection triggering, and error raising.
"""

import logging
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from pipeline.memory import check_memory_usage
from pipeline.config import PipelineConfig
from pipeline.exceptions import MemoryError


@pytest.fixture
def test_config():
    """Create a test configuration."""
    return PipelineConfig(
        external_hdd_path=Path("/tmp/test"),
        local_data_path=Path("/tmp/test_local"),
        memory_warning_threshold=0.8,
        memory_critical_threshold=0.9
    )


@pytest.fixture
def test_logger():
    """Create a test logger."""
    return logging.getLogger('test_pipeline')


def test_check_memory_usage_normal(test_logger, test_config):
    """Test memory check with normal usage (below warning threshold)."""
    # Mock psutil to return 70% memory usage
    mock_memory = MagicMock()
    mock_memory.percent = 70.0
    
    with patch('pipeline.memory.psutil.virtual_memory', return_value=mock_memory):
        with patch.object(test_logger, 'warning') as mock_warning:
            # Should not raise error or log warning
            check_memory_usage(test_logger, test_config)
            mock_warning.assert_not_called()


def test_check_memory_usage_warning_threshold(test_logger, test_config):
    """Test memory check at warning threshold (80%)."""
    # Mock psutil to return 85% memory usage
    mock_memory = MagicMock()
    mock_memory.percent = 85.0
    
    with patch('pipeline.memory.psutil.virtual_memory', return_value=mock_memory):
        with patch.object(test_logger, 'warning') as mock_warning:
            # Should log warning but not raise error
            check_memory_usage(test_logger, test_config)
            mock_warning.assert_called_once()
            assert "High memory usage: 85.0%" in mock_warning.call_args[0][0]


def test_check_memory_usage_critical_threshold_with_gc_success(test_logger, test_config):
    """Test memory check at critical threshold with successful GC."""
    # Mock psutil to return 95% initially, then 75% after GC
    mock_memory_before = MagicMock()
    mock_memory_before.percent = 95.0
    
    mock_memory_after = MagicMock()
    mock_memory_after.percent = 75.0
    
    with patch('pipeline.memory.psutil.virtual_memory', side_effect=[mock_memory_before, mock_memory_after]):
        with patch('pipeline.memory.gc.collect') as mock_gc:
            with patch.object(test_logger, 'warning') as mock_warning:
                # Should trigger GC and succeed
                check_memory_usage(test_logger, test_config)
                mock_gc.assert_called_once()
                mock_warning.assert_called_once()
                assert "Critical memory usage: 95.0%" in mock_warning.call_args[0][0]


def test_check_memory_usage_critical_threshold_with_gc_failure(test_logger, test_config):
    """Test memory check at critical threshold with failed GC."""
    # Mock psutil to return 95% both before and after GC
    mock_memory = MagicMock()
    mock_memory.percent = 95.0
    
    with patch('pipeline.memory.psutil.virtual_memory', return_value=mock_memory):
        with patch('pipeline.memory.gc.collect') as mock_gc:
            with patch.object(test_logger, 'warning') as mock_warning:
                # Should trigger GC and raise MemoryError
                with pytest.raises(MemoryError) as exc_info:
                    check_memory_usage(test_logger, test_config)
                
                mock_gc.assert_called_once()
                mock_warning.assert_called_once()
                assert "Memory usage still critical after GC: 95.0%" in str(exc_info.value)


def test_check_memory_usage_exactly_at_warning_threshold(test_logger, test_config):
    """Test memory check exactly at warning threshold (80%)."""
    # Mock psutil to return exactly 80% memory usage
    mock_memory = MagicMock()
    mock_memory.percent = 80.0
    
    with patch('pipeline.memory.psutil.virtual_memory', return_value=mock_memory):
        with patch.object(test_logger, 'warning') as mock_warning:
            # Should log warning at exactly 80%
            check_memory_usage(test_logger, test_config)
            mock_warning.assert_called_once()
            assert "High memory usage: 80.0%" in mock_warning.call_args[0][0]


def test_check_memory_usage_exactly_at_critical_threshold(test_logger, test_config):
    """Test memory check exactly at critical threshold (90%)."""
    # Mock psutil to return exactly 90% initially, then 70% after GC
    mock_memory_before = MagicMock()
    mock_memory_before.percent = 90.0
    
    mock_memory_after = MagicMock()
    mock_memory_after.percent = 70.0
    
    with patch('pipeline.memory.psutil.virtual_memory', side_effect=[mock_memory_before, mock_memory_after]):
        with patch('pipeline.memory.gc.collect') as mock_gc:
            with patch.object(test_logger, 'warning') as mock_warning:
                # Should trigger GC at exactly 90%
                check_memory_usage(test_logger, test_config)
                mock_gc.assert_called_once()
                mock_warning.assert_called_once()
                assert "Critical memory usage: 90.0%" in mock_warning.call_args[0][0]


def test_check_memory_usage_custom_thresholds(test_logger):
    """Test memory check with custom threshold values."""
    # Create config with custom thresholds
    custom_config = PipelineConfig(
        external_hdd_path=Path("/tmp/test"),
        local_data_path=Path("/tmp/test_local"),
        memory_warning_threshold=0.7,
        memory_critical_threshold=0.85
    )
    
    # Mock psutil to return 75% memory usage
    mock_memory = MagicMock()
    mock_memory.percent = 75.0
    
    with patch('pipeline.memory.psutil.virtual_memory', return_value=mock_memory):
        with patch.object(test_logger, 'warning') as mock_warning:
            # Should log warning with custom threshold (70%)
            check_memory_usage(test_logger, custom_config)
            mock_warning.assert_called_once()
            assert "High memory usage: 75.0%" in mock_warning.call_args[0][0]

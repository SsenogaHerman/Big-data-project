"""Memory management utilities for the patent data pipeline.

This module provides functions for monitoring memory usage and taking
appropriate actions when memory thresholds are exceeded.
"""

import logging
import gc
import psutil
from pipeline.config import PipelineConfig
from pipeline.exceptions import MemoryError


def check_memory_usage(logger: logging.Logger, config: PipelineConfig) -> None:
    """Monitor memory usage and take action if thresholds exceeded.
    
    This function checks current system memory usage and takes appropriate
    actions based on configured thresholds:
    - At warning threshold (default 80%): Log a warning message
    - At critical threshold (default 90%): Trigger garbage collection
    - If still critical after GC: Raise MemoryError
    
    Args:
        logger: Logger instance for recording memory status
        config: Pipeline configuration containing memory thresholds
            - memory_warning_threshold: Threshold for warning (0.0-1.0)
            - memory_critical_threshold: Threshold for critical action (0.0-1.0)
    
    Raises:
        MemoryError: If memory usage remains critical after garbage collection
    
    Example:
        >>> logger = logging.getLogger('patent_pipeline')
        >>> config = PipelineConfig(
        ...     external_hdd_path=Path("/mnt/data"),
        ...     local_data_path=Path("./data_raw"),
        ...     memory_warning_threshold=0.8,
        ...     memory_critical_threshold=0.9
        ... )
        >>> check_memory_usage(logger, config)  # Logs warning or raises error if needed
    
    Requirements:
        - 11.3: Monitor memory usage and log warnings when usage exceeds 80%
        - 11.6: Trigger garbage collection when memory usage exceeds 90%
    """
    # Get current memory usage
    memory = psutil.virtual_memory()
    usage_percent = memory.percent / 100.0
    
    # Check if critical threshold exceeded
    if usage_percent >= config.memory_critical_threshold:
        logger.warning(
            f"Critical memory usage: {usage_percent:.1%}. "
            f"Triggering garbage collection."
        )
        gc.collect()
        
        # Check again after garbage collection
        memory = psutil.virtual_memory()
        usage_percent = memory.percent / 100.0
        
        if usage_percent >= config.memory_critical_threshold:
            raise MemoryError(
                f"Memory usage still critical after GC: {usage_percent:.1%}"
            )
    
    # Check if warning threshold exceeded
    elif usage_percent >= config.memory_warning_threshold:
        logger.warning(
            f"High memory usage: {usage_percent:.1%}. "
            f"Consider reducing chunk size."
        )

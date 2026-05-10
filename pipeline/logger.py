"""Logging configuration for the patent data pipeline.

This module provides logging setup functionality with both console and file
handlers, supporting configurable log levels and automatic log rotation.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from pipeline.config import PipelineConfig


def setup_logging(config: PipelineConfig) -> logging.Logger:
    """Configure logging with console and file handlers.
    
    Sets up a logger with two handlers:
    - Console handler: INFO level, simplified format
    - Rotating file handler: DEBUG level, detailed format with function and line number
    
    The file handler automatically rotates log files when they exceed the configured
    maximum size, keeping a specified number of backup files.
    
    Args:
        config: Pipeline configuration containing logging parameters
            - log_level: Overall logger level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            - log_file: Path to log file
            - log_max_size: Maximum log file size in bytes before rotation
            - log_backup_count: Number of backup log files to keep
    
    Returns:
        Configured logger instance for the patent pipeline
    
    Example:
        >>> config = PipelineConfig(
        ...     external_hdd_path=Path("/mnt/data"),
        ...     local_data_path=Path("./data_raw"),
        ...     log_level="INFO",
        ...     log_file=Path("logs/pipeline.log"),
        ...     log_max_size=10485760,  # 10MB
        ...     log_backup_count=5
        ... )
        >>> logger = setup_logging(config)
        >>> logger.info("Pipeline started")
    """
    # Create logger
    logger = logging.getLogger('patent_pipeline')
    logger.setLevel(getattr(logging, config.log_level))
    
    # Remove any existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Console handler - INFO level with simplified format
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_format)
    
    # Ensure log directory exists
    log_dir = config.log_file.parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # File handler with rotation - DEBUG level with detailed format
    file_handler = RotatingFileHandler(
        config.log_file,
        maxBytes=config.log_max_size,
        backupCount=config.log_backup_count
    )
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_format)
    
    # Add handlers to logger
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger

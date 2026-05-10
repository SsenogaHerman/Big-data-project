"""
Patent Data Pipeline System

A Python-based ETL system for processing large-scale USPTO patent datasets.
"""

__version__ = "0.1.0"
__author__ = "Patent Data Pipeline Team"

# Export exception classes for convenient imports
from pipeline.exceptions import (
    PipelineError,
    ConfigurationError,
    DataValidationError,
    DatabaseError,
    FileTransferError,
    MemoryError
)

__all__ = [
    "PipelineError",
    "ConfigurationError",
    "DataValidationError",
    "DatabaseError",
    "FileTransferError",
    "MemoryError",
]

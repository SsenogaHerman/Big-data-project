"""
Custom exception classes for the patent data pipeline.

This module defines the exception hierarchy used throughout the pipeline
for error handling and reporting.
"""


class PipelineError(Exception):
    """Base exception for all pipeline errors."""
    pass


class ConfigurationError(PipelineError):
    """Configuration validation or loading errors."""
    pass


class DataValidationError(PipelineError):
    """Data validation errors."""
    pass


class DatabaseError(PipelineError):
    """Database operation errors."""
    pass


class FileTransferError(PipelineError):
    """File transfer operation errors."""
    pass


class MemoryError(PipelineError):
    """Memory management errors."""
    pass

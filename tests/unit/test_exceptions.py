"""
Unit tests for custom exception classes.

Tests verify the exception hierarchy and basic exception behavior.
"""

import pytest
from pipeline.exceptions import (
    PipelineError,
    ConfigurationError,
    DataValidationError,
    DatabaseError,
    FileTransferError,
    MemoryError
)


class TestExceptionHierarchy:
    """Test the exception class hierarchy."""
    
    def test_pipeline_error_is_base_exception(self):
        """PipelineError should inherit from Exception."""
        assert issubclass(PipelineError, Exception)
    
    def test_configuration_error_inherits_from_pipeline_error(self):
        """ConfigurationError should inherit from PipelineError."""
        assert issubclass(ConfigurationError, PipelineError)
    
    def test_data_validation_error_inherits_from_pipeline_error(self):
        """DataValidationError should inherit from PipelineError."""
        assert issubclass(DataValidationError, PipelineError)
    
    def test_database_error_inherits_from_pipeline_error(self):
        """DatabaseError should inherit from PipelineError."""
        assert issubclass(DatabaseError, PipelineError)
    
    def test_file_transfer_error_inherits_from_pipeline_error(self):
        """FileTransferError should inherit from PipelineError."""
        assert issubclass(FileTransferError, PipelineError)
    
    def test_memory_error_inherits_from_pipeline_error(self):
        """MemoryError should inherit from PipelineError."""
        assert issubclass(MemoryError, PipelineError)


class TestExceptionRaising:
    """Test that exceptions can be raised and caught correctly."""
    
    def test_raise_pipeline_error(self):
        """PipelineError can be raised with a message."""
        with pytest.raises(PipelineError, match="test error"):
            raise PipelineError("test error")
    
    def test_raise_configuration_error(self):
        """ConfigurationError can be raised with a message."""
        with pytest.raises(ConfigurationError, match="invalid config"):
            raise ConfigurationError("invalid config")
    
    def test_raise_data_validation_error(self):
        """DataValidationError can be raised with a message."""
        with pytest.raises(DataValidationError, match="invalid data"):
            raise DataValidationError("invalid data")
    
    def test_raise_database_error(self):
        """DatabaseError can be raised with a message."""
        with pytest.raises(DatabaseError, match="connection failed"):
            raise DatabaseError("connection failed")
    
    def test_raise_file_transfer_error(self):
        """FileTransferError can be raised with a message."""
        with pytest.raises(FileTransferError, match="copy failed"):
            raise FileTransferError("copy failed")
    
    def test_raise_memory_error(self):
        """MemoryError can be raised with a message."""
        with pytest.raises(MemoryError, match="out of memory"):
            raise MemoryError("out of memory")


class TestExceptionCatching:
    """Test that specific exceptions can be caught as PipelineError."""
    
    def test_catch_configuration_error_as_pipeline_error(self):
        """ConfigurationError can be caught as PipelineError."""
        with pytest.raises(PipelineError):
            raise ConfigurationError("test")
    
    def test_catch_data_validation_error_as_pipeline_error(self):
        """DataValidationError can be caught as PipelineError."""
        with pytest.raises(PipelineError):
            raise DataValidationError("test")
    
    def test_catch_database_error_as_pipeline_error(self):
        """DatabaseError can be caught as PipelineError."""
        with pytest.raises(PipelineError):
            raise DatabaseError("test")
    
    def test_catch_file_transfer_error_as_pipeline_error(self):
        """FileTransferError can be caught as PipelineError."""
        with pytest.raises(PipelineError):
            raise FileTransferError("test")
    
    def test_catch_memory_error_as_pipeline_error(self):
        """MemoryError can be caught as PipelineError."""
        with pytest.raises(PipelineError):
            raise MemoryError("test")


class TestExceptionMessages:
    """Test that exception messages are preserved."""
    
    def test_pipeline_error_message(self):
        """PipelineError preserves the error message."""
        message = "This is a test error message"
        try:
            raise PipelineError(message)
        except PipelineError as e:
            assert str(e) == message
    
    def test_configuration_error_message(self):
        """ConfigurationError preserves the error message."""
        message = "Invalid configuration parameter"
        try:
            raise ConfigurationError(message)
        except ConfigurationError as e:
            assert str(e) == message
    
    def test_data_validation_error_message(self):
        """DataValidationError preserves the error message."""
        message = "Data validation failed for column X"
        try:
            raise DataValidationError(message)
        except DataValidationError as e:
            assert str(e) == message
    
    def test_database_error_message(self):
        """DatabaseError preserves the error message."""
        message = "Database connection timeout"
        try:
            raise DatabaseError(message)
        except DatabaseError as e:
            assert str(e) == message
    
    def test_file_transfer_error_message(self):
        """FileTransferError preserves the error message."""
        message = "Failed to copy file from external drive"
        try:
            raise FileTransferError(message)
        except FileTransferError as e:
            assert str(e) == message
    
    def test_memory_error_message(self):
        """MemoryError preserves the error message."""
        message = "Memory usage exceeded 90% threshold"
        try:
            raise MemoryError(message)
        except MemoryError as e:
            assert str(e) == message

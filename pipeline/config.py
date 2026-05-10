"""Configuration management for the patent data pipeline.

This module defines the PipelineConfig dataclass that holds all configuration
parameters for the pipeline, including file processing, database, data cleaning,
logging, output, and memory management settings.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List
import yaml
import json


@dataclass
class PipelineConfig:
    """Pipeline configuration parameters.
    
    This dataclass encapsulates all configuration settings for the patent data
    pipeline, providing default values and validation methods.
    
    Attributes:
        external_hdd_path: Path to external HDD containing source TSV files
        local_data_path: Path to local directory for temporary file storage
        chunk_size: Number of rows to process per chunk (default: 10000)
        db_path: Path to SQLite database file (default: data/patents.db)
        batch_size: Number of rows per database batch insert (default: 1000)
        max_retries: Maximum retry attempts for database operations (default: 3)
        missing_value_strategy: Strategy for handling missing values ('drop', 'fill', 'keep')
        remove_duplicates: Whether to remove duplicate records (default: True)
        normalize_text: Whether to normalize text fields (default: True)
        log_level: Logging level (default: INFO)
        log_file: Path to log file (default: logs/pipeline.log)
        log_max_size: Maximum log file size in bytes (default: 10MB)
        log_backup_count: Number of backup log files to keep (default: 5)
        output_dir: Directory for output files (default: output)
        default_output_format: Default output format ('console', 'csv', 'json')
        memory_warning_threshold: Memory usage threshold for warnings (default: 0.8)
        memory_critical_threshold: Memory usage threshold for critical alerts (default: 0.9)
    """
    
    # File processing
    external_hdd_path: Path
    local_data_path: Path
    chunk_size: int = 10000
    
    # Database
    db_path: Path = Path("data/patents.db")
    batch_size: int = 1000
    max_retries: int = 3
    
    # Data cleaning
    missing_value_strategy: str = "drop"  # 'drop', 'fill', 'keep'
    remove_duplicates: bool = True
    normalize_text: bool = True
    
    # Logging
    log_level: str = "INFO"
    log_file: Path = Path("logs/pipeline.log")
    log_max_size: int = 10 * 1024 * 1024  # 10MB
    log_backup_count: int = 5
    
    # Output
    output_dir: Path = Path("output")
    default_output_format: str = "console"  # 'console', 'csv', 'json'
    
    # Memory management
    memory_warning_threshold: float = 0.8  # 80%
    memory_critical_threshold: float = 0.9  # 90%
    
    @classmethod
    def from_yaml(cls, config_path: Path) -> 'PipelineConfig':
        """Load configuration from YAML file.
        
        Args:
            config_path: Path to YAML configuration file
            
        Returns:
            PipelineConfig instance with loaded settings
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If YAML parsing fails
        """
        with open(config_path, 'r') as f:
            config_dict = yaml.safe_load(f)
        
        # Convert string paths to Path objects
        if 'external_hdd_path' in config_dict:
            config_dict['external_hdd_path'] = Path(config_dict['external_hdd_path'])
        if 'local_data_path' in config_dict:
            config_dict['local_data_path'] = Path(config_dict['local_data_path'])
        if 'db_path' in config_dict:
            config_dict['db_path'] = Path(config_dict['db_path'])
        if 'log_file' in config_dict:
            config_dict['log_file'] = Path(config_dict['log_file'])
        if 'output_dir' in config_dict:
            config_dict['output_dir'] = Path(config_dict['output_dir'])
        
        return cls(**config_dict)
    
    @classmethod
    def from_json(cls, config_path: Path) -> 'PipelineConfig':
        """Load configuration from JSON file.
        
        Args:
            config_path: Path to JSON configuration file
            
        Returns:
            PipelineConfig instance with loaded settings
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            json.JSONDecodeError: If JSON parsing fails
        """
        with open(config_path, 'r') as f:
            config_dict = json.load(f)
        
        # Convert string paths to Path objects
        if 'external_hdd_path' in config_dict:
            config_dict['external_hdd_path'] = Path(config_dict['external_hdd_path'])
        if 'local_data_path' in config_dict:
            config_dict['local_data_path'] = Path(config_dict['local_data_path'])
        if 'db_path' in config_dict:
            config_dict['db_path'] = Path(config_dict['db_path'])
        if 'log_file' in config_dict:
            config_dict['log_file'] = Path(config_dict['log_file'])
        if 'output_dir' in config_dict:
            config_dict['output_dir'] = Path(config_dict['output_dir'])
        
        return cls(**config_dict)
    
    def validate(self) -> List[str]:
        """Validate configuration parameters.
        
        Checks that all configuration values are valid and consistent.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Validate chunk_size
        if self.chunk_size <= 0:
            errors.append(f"chunk_size must be positive, got {self.chunk_size}")
        
        # Validate batch_size
        if self.batch_size <= 0:
            errors.append(f"batch_size must be positive, got {self.batch_size}")
        
        # Validate max_retries
        if self.max_retries < 0:
            errors.append(f"max_retries must be non-negative, got {self.max_retries}")
        
        # Validate missing_value_strategy
        valid_strategies = ['drop', 'fill', 'keep']
        if self.missing_value_strategy not in valid_strategies:
            errors.append(
                f"missing_value_strategy must be one of {valid_strategies}, "
                f"got '{self.missing_value_strategy}'"
            )
        
        # Validate log_level
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.log_level not in valid_log_levels:
            errors.append(
                f"log_level must be one of {valid_log_levels}, "
                f"got '{self.log_level}'"
            )
        
        # Validate log_max_size
        if self.log_max_size <= 0:
            errors.append(f"log_max_size must be positive, got {self.log_max_size}")
        
        # Validate log_backup_count
        if self.log_backup_count < 0:
            errors.append(f"log_backup_count must be non-negative, got {self.log_backup_count}")
        
        # Validate default_output_format
        valid_formats = ['console', 'csv', 'json']
        if self.default_output_format not in valid_formats:
            errors.append(
                f"default_output_format must be one of {valid_formats}, "
                f"got '{self.default_output_format}'"
            )
        
        # Validate memory thresholds
        if not (0.0 <= self.memory_warning_threshold <= 1.0):
            errors.append(
                f"memory_warning_threshold must be between 0.0 and 1.0, "
                f"got {self.memory_warning_threshold}"
            )
        
        if not (0.0 <= self.memory_critical_threshold <= 1.0):
            errors.append(
                f"memory_critical_threshold must be between 0.0 and 1.0, "
                f"got {self.memory_critical_threshold}"
            )
        
        if self.memory_warning_threshold >= self.memory_critical_threshold:
            errors.append(
                f"memory_warning_threshold ({self.memory_warning_threshold}) must be "
                f"less than memory_critical_threshold ({self.memory_critical_threshold})"
            )
        
        # Validate paths exist (for external_hdd_path)
        if not self.external_hdd_path.exists():
            errors.append(f"external_hdd_path does not exist: {self.external_hdd_path}")
        
        return errors

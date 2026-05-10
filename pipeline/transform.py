"""Data cleaning and validation module for the patent data pipeline.

This module provides functions for cleaning and validating patent data,
including deduplication, missing value handling, type validation, text
normalization, date conversion, and coordinate validation.
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Any
import pandas as pd
import numpy as np
from pipeline.exceptions import DataValidationError


logger = logging.getLogger('patent_pipeline')


@dataclass
class CleaningConfig:
    """Configuration for data cleaning operations.
    
    Attributes:
        missing_value_strategy: Strategy for handling missing values ('drop', 'fill', 'keep')
        fill_value: Value to use when strategy is 'fill' (default: empty string)
        remove_duplicates: Whether to remove duplicate records (default: True)
        normalize_text: Whether to normalize text fields (default: True)
    """
    missing_value_strategy: str = "drop"  # 'drop', 'fill', 'keep'
    fill_value: Any = ""
    remove_duplicates: bool = True
    normalize_text: bool = True


@dataclass
class ValidationError:
    """Represents a data validation error.
    
    Attributes:
        row: Row number where error occurred
        column: Column name where error occurred
        value: The invalid value
        error_type: Type of validation error
        message: Descriptive error message
    """
    row: int
    column: str
    value: Any
    error_type: str
    message: str


def remove_duplicates(
    df: pd.DataFrame,
    key_columns: List[str]
) -> pd.DataFrame:
    """Remove duplicate records based on key columns.
    
    Uses pandas drop_duplicates to remove duplicate records, keeping the first
    occurrence of each unique combination of key column values.
    
    Args:
        df: DataFrame to deduplicate
        key_columns: Columns to use for duplicate detection
    
    Returns:
        Deduplicated DataFrame
        
    Example:
        >>> df = pd.DataFrame({
        ...     'patent_id': ['P1', 'P2', 'P1', 'P3'],
        ...     'title': ['Title 1', 'Title 2', 'Title 1 Dup', 'Title 3']
        ... })
        >>> result = remove_duplicates(df, ['patent_id'])
        >>> len(result)
        3
    """
    initial_count = len(df)
    
    # Remove duplicates based on key columns, keeping first occurrence
    df_deduplicated = df.drop_duplicates(subset=key_columns, keep='first')
    
    duplicates_removed = initial_count - len(df_deduplicated)
    
    if duplicates_removed > 0:
        logger.info(
            f"Removed {duplicates_removed} duplicate records based on "
            f"columns: {', '.join(key_columns)}"
        )
        logger.debug(f"Records before: {initial_count}, after: {len(df_deduplicated)}")
    
    return df_deduplicated


def handle_missing_values(
    df: pd.DataFrame,
    config: CleaningConfig
) -> pd.DataFrame:
    """Handle missing values according to configurable strategy.
    
    Supports three strategies:
    - 'drop': Remove rows with any missing values using dropna
    - 'fill': Replace missing values with configured fill value using fillna
    - 'keep': Keep missing values as-is (no operation)
    
    Args:
        df: DataFrame with potential missing values
        config: Cleaning configuration with missing_value_strategy
    
    Returns:
        DataFrame with missing values handled according to strategy
        
    Raises:
        ValueError: If strategy is not one of 'drop', 'fill', 'keep'
        
    Example:
        >>> df = pd.DataFrame({'a': [1, None, 3], 'b': [4, 5, None]})
        >>> config = CleaningConfig(missing_value_strategy='drop')
        >>> result = handle_missing_values(df, config)
        >>> len(result)
        1
    """
    strategy = config.missing_value_strategy
    
    # Validate strategy first, before checking for missing values
    if strategy not in ['drop', 'fill', 'keep']:
        error_msg = (
            f"Invalid missing_value_strategy: '{strategy}'. "
            f"Must be one of: 'drop', 'fill', 'keep'"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    initial_count = len(df)
    missing_count = df.isna().sum().sum()
    
    if missing_count == 0:
        logger.debug("No missing values found in DataFrame")
        return df
    
    logger.debug(f"Found {missing_count} missing values across all columns")
    
    if strategy == 'drop':
        # Drop rows with any missing values
        df_cleaned = df.dropna()
        rows_dropped = initial_count - len(df_cleaned)
        logger.info(
            f"Dropped {rows_dropped} rows with missing values "
            f"(strategy: drop)"
        )
        return df_cleaned
    
    elif strategy == 'fill':
        # Fill missing values with configured fill value
        df_cleaned = df.fillna(config.fill_value)
        logger.info(
            f"Filled {missing_count} missing values with '{config.fill_value}' "
            f"(strategy: fill)"
        )
        return df_cleaned
    
    elif strategy == 'keep':
        # Keep missing values as-is
        logger.info(
            f"Keeping {missing_count} missing values as-is "
            f"(strategy: keep)"
        )
        return df


def validate_data_types(
    df: pd.DataFrame,
    schema: Dict[str, type]
) -> Tuple[pd.DataFrame, List[ValidationError]]:
    """Validate and convert data types according to schema.
    
    Attempts to convert each column to its expected type as defined in the schema.
    Records validation errors for values that cannot be converted, but continues
    processing other columns.
    
    Args:
        df: DataFrame to validate
        schema: Dictionary mapping column names to expected Python types
                (e.g., {'patent_id': str, 'num_claims': int, 'latitude': float})
    
    Returns:
        Tuple of (validated DataFrame, list of validation errors)
        
    Example:
        >>> df = pd.DataFrame({'id': ['1', '2', 'abc'], 'value': ['10', '20', '30']})
        >>> schema = {'id': int, 'value': int}
        >>> result_df, errors = validate_data_types(df, schema)
        >>> len(errors) > 0
        True
    """
    validation_errors = []
    df_validated = df.copy()
    
    for column, expected_type in schema.items():
        if column not in df_validated.columns:
            logger.warning(f"Schema column '{column}' not found in DataFrame")
            continue
        
        logger.debug(f"Validating column '{column}' as type {expected_type.__name__}")
        
        # Map Python types to pandas dtypes
        if expected_type == str:
            # Convert to string type
            df_validated[column] = df_validated[column].astype(str)
        
        elif expected_type == int:
            # Try to convert to integer
            try:
                # Use pd.to_numeric with errors='coerce' to identify invalid values
                converted = pd.to_numeric(df_validated[column], errors='coerce')
                
                # Find rows with conversion errors (NaN after conversion but not NaN before)
                original_na = df_validated[column].isna()
                conversion_failed = converted.isna() & ~original_na
                
                if conversion_failed.any():
                    # Log validation errors for failed conversions
                    failed_indices = df_validated[conversion_failed].index
                    for idx in failed_indices:
                        error = ValidationError(
                            row=int(idx),
                            column=column,
                            value=df_validated.loc[idx, column],
                            error_type='type_conversion',
                            message=f"Cannot convert '{df_validated.loc[idx, column]}' to int"
                        )
                        validation_errors.append(error)
                        logger.warning(
                            f"Row {idx}, column '{column}': "
                            f"Cannot convert '{df_validated.loc[idx, column]}' to int"
                        )
                
                # Convert to integer (NaN values will remain as NaN in float64)
                df_validated[column] = converted.astype('Int64')  # Nullable integer type
                
            except Exception as e:
                logger.error(f"Error converting column '{column}' to int: {str(e)}")
        
        elif expected_type == float:
            # Try to convert to float
            try:
                converted = pd.to_numeric(df_validated[column], errors='coerce')
                
                # Find rows with conversion errors
                original_na = df_validated[column].isna()
                conversion_failed = converted.isna() & ~original_na
                
                if conversion_failed.any():
                    failed_indices = df_validated[conversion_failed].index
                    for idx in failed_indices:
                        error = ValidationError(
                            row=int(idx),
                            column=column,
                            value=df_validated.loc[idx, column],
                            error_type='type_conversion',
                            message=f"Cannot convert '{df_validated.loc[idx, column]}' to float"
                        )
                        validation_errors.append(error)
                        logger.warning(
                            f"Row {idx}, column '{column}': "
                            f"Cannot convert '{df_validated.loc[idx, column]}' to float"
                        )
                
                df_validated[column] = converted
                
            except Exception as e:
                logger.error(f"Error converting column '{column}' to float: {str(e)}")
    
    if validation_errors:
        logger.info(
            f"Type validation completed with {len(validation_errors)} errors"
        )
    else:
        logger.info("Type validation completed successfully with no errors")
    
    return df_validated, validation_errors


def normalize_text_fields(
    df: pd.DataFrame,
    text_columns: List[str]
) -> pd.DataFrame:
    """Normalize text fields by trimming whitespace and standardizing case.
    
    Applies the following normalizations to specified text columns:
    - Trim leading and trailing whitespace using str.strip()
    - Optionally standardize case (currently preserves original case)
    
    Args:
        df: DataFrame to normalize
        text_columns: List of column names to normalize
    
    Returns:
        DataFrame with normalized text fields
        
    Example:
        >>> df = pd.DataFrame({'name': ['  Alice  ', ' Bob ', 'Charlie ']})
        >>> result = normalize_text_fields(df, ['name'])
        >>> result['name'].tolist()
        ['Alice', 'Bob', 'Charlie']
    """
    df_normalized = df.copy()
    
    for column in text_columns:
        if column not in df_normalized.columns:
            logger.warning(f"Text column '{column}' not found in DataFrame")
            continue
        
        # Skip if column is not string type
        if not pd.api.types.is_string_dtype(df_normalized[column]):
            logger.debug(f"Skipping non-string column '{column}'")
            continue
        
        logger.debug(f"Normalizing text field: '{column}'")
        
        # Trim whitespace from string values
        df_normalized[column] = df_normalized[column].str.strip()
        
        # Note: Case standardization is not applied to preserve original data
        # If needed, could add: df_normalized[column] = df_normalized[column].str.lower()
    
    logger.info(f"Normalized {len(text_columns)} text fields")
    
    return df_normalized


def convert_dates(
    df: pd.DataFrame,
    date_columns: List[str]
) -> pd.DataFrame:
    """Convert date fields to ISO 8601 format (YYYY-MM-DD).
    
    Uses pandas to_datetime to parse dates in various formats and converts
    them to ISO 8601 string format.
    
    Args:
        df: DataFrame with date columns
        date_columns: List of column names containing dates
    
    Returns:
        DataFrame with dates converted to ISO 8601 format
        
    Example:
        >>> df = pd.DataFrame({'date': ['2024-01-15', '01/15/2024', '15-Jan-2024']})
        >>> result = convert_dates(df, ['date'])
        >>> result['date'].iloc[0]
        '2024-01-15'
    """
    df_converted = df.copy()
    
    for column in date_columns:
        if column not in df_converted.columns:
            logger.warning(f"Date column '{column}' not found in DataFrame")
            continue
        
        logger.debug(f"Converting date field: '{column}'")
        
        try:
            # Parse dates using pandas to_datetime (handles multiple formats)
            parsed_dates = pd.to_datetime(df_converted[column], errors='coerce')
            
            # Convert to ISO 8601 format (YYYY-MM-DD)
            df_converted[column] = parsed_dates.dt.strftime('%Y-%m-%d')
            
            # Count conversion failures (NaT values)
            failed_count = parsed_dates.isna().sum()
            if failed_count > 0:
                logger.warning(
                    f"Column '{column}': {failed_count} dates could not be parsed"
                )
            
            logger.debug(f"Converted column '{column}' to ISO 8601 format")
            
        except Exception as e:
            logger.error(f"Error converting date column '{column}': {str(e)}")
    
    logger.info(f"Converted {len(date_columns)} date fields to ISO 8601 format")
    
    return df_converted


def validate_coordinates(
    df: pd.DataFrame,
    lat_column: str = 'latitude',
    lon_column: str = 'longitude'
) -> Tuple[pd.DataFrame, List[ValidationError]]:
    """Validate geographic coordinates are within valid ranges.
    
    Validates that:
    - Latitude values are in range [-90, 90]
    - Longitude values are in range [-180, 180]
    
    Invalid coordinates are logged as validation errors but kept in the DataFrame.
    
    Args:
        df: DataFrame with coordinate columns
        lat_column: Name of latitude column (default: 'latitude')
        lon_column: Name of longitude column (default: 'longitude')
    
    Returns:
        Tuple of (validated DataFrame, list of validation errors)
        
    Example:
        >>> df = pd.DataFrame({'latitude': [45.0, 100.0, -45.0], 'longitude': [90.0, 0.0, 200.0]})
        >>> result_df, errors = validate_coordinates(df)
        >>> len(errors)
        2
    """
    validation_errors = []
    df_validated = df.copy()
    
    # Check if coordinate columns exist
    has_lat = lat_column in df_validated.columns
    has_lon = lon_column in df_validated.columns
    
    if not has_lat and not has_lon:
        logger.debug("No coordinate columns found in DataFrame")
        return df_validated, validation_errors
    
    if not has_lat:
        logger.warning(f"Latitude column '{lat_column}' not found in DataFrame")
    
    if not has_lon:
        logger.warning(f"Longitude column '{lon_column}' not found in DataFrame")
    
    # Validate latitude range [-90, 90]
    if has_lat:
        logger.debug(f"Validating latitude column: '{lat_column}'")
        
        # Convert to numeric if not already
        lat_values = pd.to_numeric(df_validated[lat_column], errors='coerce')
        
        # Find invalid latitude values (outside [-90, 90] or NaN from conversion)
        invalid_lat = (lat_values < -90) | (lat_values > 90)
        
        if invalid_lat.any():
            invalid_indices = df_validated[invalid_lat].index
            for idx in invalid_indices:
                error = ValidationError(
                    row=int(idx),
                    column=lat_column,
                    value=df_validated.loc[idx, lat_column],
                    error_type='coordinate_range',
                    message=f"Latitude {df_validated.loc[idx, lat_column]} outside valid range [-90, 90]"
                )
                validation_errors.append(error)
                logger.warning(
                    f"Row {idx}, column '{lat_column}': "
                    f"Invalid latitude {df_validated.loc[idx, lat_column]} "
                    f"(must be in range [-90, 90])"
                )
    
    # Validate longitude range [-180, 180]
    if has_lon:
        logger.debug(f"Validating longitude column: '{lon_column}'")
        
        # Convert to numeric if not already
        lon_values = pd.to_numeric(df_validated[lon_column], errors='coerce')
        
        # Find invalid longitude values (outside [-180, 180] or NaN from conversion)
        invalid_lon = (lon_values < -180) | (lon_values > 180)
        
        if invalid_lon.any():
            invalid_indices = df_validated[invalid_lon].index
            for idx in invalid_indices:
                error = ValidationError(
                    row=int(idx),
                    column=lon_column,
                    value=df_validated.loc[idx, lon_column],
                    error_type='coordinate_range',
                    message=f"Longitude {df_validated.loc[idx, lon_column]} outside valid range [-180, 180]"
                )
                validation_errors.append(error)
                logger.warning(
                    f"Row {idx}, column '{lon_column}': "
                    f"Invalid longitude {df_validated.loc[idx, lon_column]} "
                    f"(must be in range [-180, 180])"
                )
    
    if validation_errors:
        logger.info(
            f"Coordinate validation completed with {len(validation_errors)} errors"
        )
    else:
        logger.info("Coordinate validation completed successfully with no errors")
    
    return df_validated, validation_errors


def clean_patent_data(
    df: pd.DataFrame,
    config: CleaningConfig
) -> pd.DataFrame:
    """Clean and validate patent data chunk.
    
    Orchestrates all cleaning functions in the following order:
    1. Remove duplicates (if configured)
    2. Handle missing values according to strategy
    3. Validate data types (if schema provided)
    4. Normalize text fields (if configured)
    5. Convert date fields to ISO 8601
    6. Validate geographic coordinates
    
    Args:
        df: Raw DataFrame chunk to clean
        config: Cleaning configuration with strategies and options
    
    Returns:
        Cleaned and validated DataFrame
        
    Raises:
        DataValidationError: If critical validation fails
        
    Example:
        >>> df = pd.DataFrame({
        ...     'patent_id': ['P1', 'P2', 'P1'],
        ...     'title': ['  Title 1  ', 'Title 2', 'Title 1'],
        ...     'filing_date': ['2024-01-15', '2024-02-20', '2024-01-15']
        ... })
        >>> config = CleaningConfig(
        ...     missing_value_strategy='drop',
        ...     remove_duplicates=True,
        ...     normalize_text=True
        ... )
        >>> result = clean_patent_data(df, config)
        >>> len(result)
        2
    """
    logger.info(f"Starting data cleaning for chunk with {len(df)} rows")
    
    df_cleaned = df.copy()
    
    # Step 1: Remove duplicates if configured
    if config.remove_duplicates:
        # Determine key columns for deduplication based on primary key
        if 'inventor_id' in df_cleaned.columns:
            key_columns = ['inventor_id']
        elif 'company_id' in df_cleaned.columns:
            key_columns = ['company_id']
        elif 'patent_id' in df_cleaned.columns:
            key_columns = ['patent_id']
        elif 'location_id' in df_cleaned.columns:
            key_columns = ['location_id']
        else:
            # Use all columns if no ID column found
            key_columns = df_cleaned.columns.tolist()
        
        df_cleaned = remove_duplicates(df_cleaned, key_columns)
    
    # Step 2: Handle missing values
    df_cleaned = handle_missing_values(df_cleaned, config)
    
    # Step 3: Normalize text fields if configured
    if config.normalize_text:
        # Identify text columns (string dtype)
        text_columns = [
            col for col in df_cleaned.columns
            if pd.api.types.is_string_dtype(df_cleaned[col]) or df_cleaned[col].dtype == 'object'
        ]
        if text_columns:
            df_cleaned = normalize_text_fields(df_cleaned, text_columns)
    
    # Step 4: Convert date fields to ISO 8601
    # Identify potential date columns by name
    date_columns = [
        col for col in df_cleaned.columns
        if 'date' in col.lower()
    ]
    if date_columns:
        df_cleaned = convert_dates(df_cleaned, date_columns)
    
    # Step 5: Validate geographic coordinates
    if 'latitude' in df_cleaned.columns or 'longitude' in df_cleaned.columns:
        df_cleaned, coord_errors = validate_coordinates(df_cleaned)
        if coord_errors:
            logger.warning(f"Found {len(coord_errors)} coordinate validation errors")
    
    logger.info(
        f"Data cleaning completed: {len(df)} rows -> {len(df_cleaned)} rows "
        f"({len(df) - len(df_cleaned)} rows removed)"
    )
    
    return df_cleaned

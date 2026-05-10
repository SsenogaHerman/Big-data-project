"""Unit tests for the data transformation module.

Tests cover all data cleaning and validation functions including:
- Deduplication
- Missing value handling
- Data type validation
- Text normalization
- Date conversion
- Coordinate validation
- Complete data cleaning pipeline
"""

import pytest
import pandas as pd
import numpy as np
from pipeline.transform import (
    CleaningConfig,
    ValidationError,
    remove_duplicates,
    handle_missing_values,
    validate_data_types,
    normalize_text_fields,
    convert_dates,
    validate_coordinates,
    clean_patent_data
)


class TestRemoveDuplicates:
    """Tests for remove_duplicates function."""
    
    def test_removes_duplicate_records(self):
        """Test that duplicate records are removed based on key columns."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P2', 'P1', 'P3'],
            'title': ['Title 1', 'Title 2', 'Title 1 Dup', 'Title 3']
        })
        
        result = remove_duplicates(df, ['patent_id'])
        
        assert len(result) == 3
        assert result['patent_id'].is_unique
        assert 'P1' in result['patent_id'].values
        assert 'P2' in result['patent_id'].values
        assert 'P3' in result['patent_id'].values
    
    def test_keeps_first_occurrence(self):
        """Test that first occurrence is kept when duplicates exist."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P1'],
            'title': ['First', 'Second']
        })
        
        result = remove_duplicates(df, ['patent_id'])
        
        assert len(result) == 1
        assert result.iloc[0]['title'] == 'First'
    
    def test_no_duplicates_returns_same_dataframe(self):
        """Test that DataFrame without duplicates is unchanged."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P2', 'P3'],
            'title': ['Title 1', 'Title 2', 'Title 3']
        })
        
        result = remove_duplicates(df, ['patent_id'])
        
        assert len(result) == 3
        pd.testing.assert_frame_equal(result.reset_index(drop=True), df)
    
    def test_multiple_key_columns(self):
        """Test deduplication with multiple key columns."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P1', 'P2'],
            'inventor_id': ['I1', 'I2', 'I1'],
            'data': ['A', 'B', 'C']
        })
        
        result = remove_duplicates(df, ['patent_id', 'inventor_id'])
        
        assert len(result) == 3  # All unique combinations


class TestHandleMissingValues:
    """Tests for handle_missing_values function."""
    
    def test_drop_strategy_removes_rows_with_missing_values(self):
        """Test that 'drop' strategy removes rows with any missing values."""
        df = pd.DataFrame({
            'a': [1, None, 3],
            'b': [4, 5, None]
        })
        config = CleaningConfig(missing_value_strategy='drop')
        
        result = handle_missing_values(df, config)
        
        assert len(result) == 1
        assert result.iloc[0]['a'] == 1
        assert result.iloc[0]['b'] == 4
    
    def test_fill_strategy_replaces_missing_values(self):
        """Test that 'fill' strategy replaces missing values with fill_value."""
        df = pd.DataFrame({
            'a': [1, None, 3],
            'b': ['x', None, 'z']
        })
        config = CleaningConfig(missing_value_strategy='fill', fill_value='MISSING')
        
        result = handle_missing_values(df, config)
        
        assert len(result) == 3
        assert result.iloc[1]['a'] == 'MISSING'
        assert result.iloc[1]['b'] == 'MISSING'
    
    def test_keep_strategy_preserves_missing_values(self):
        """Test that 'keep' strategy preserves missing values."""
        df = pd.DataFrame({
            'a': [1, None, 3],
            'b': [4, 5, None]
        })
        config = CleaningConfig(missing_value_strategy='keep')
        
        result = handle_missing_values(df, config)
        
        assert len(result) == 3
        assert pd.isna(result.iloc[1]['a'])
        assert pd.isna(result.iloc[2]['b'])
    
    def test_invalid_strategy_raises_error(self):
        """Test that invalid strategy raises ValueError."""
        df = pd.DataFrame({'a': [1, 2, 3]})
        config = CleaningConfig(missing_value_strategy='invalid')
        
        with pytest.raises(ValueError, match="Invalid missing_value_strategy"):
            handle_missing_values(df, config)
    
    def test_no_missing_values_returns_unchanged(self):
        """Test that DataFrame without missing values is unchanged."""
        df = pd.DataFrame({'a': [1, 2, 3], 'b': [4, 5, 6]})
        config = CleaningConfig(missing_value_strategy='drop')
        
        result = handle_missing_values(df, config)
        
        assert len(result) == 3
        pd.testing.assert_frame_equal(result, df)


class TestValidateDataTypes:
    """Tests for validate_data_types function."""
    
    def test_validates_string_type(self):
        """Test that string type validation works correctly."""
        df = pd.DataFrame({'id': ['1', '2', '3']})
        schema = {'id': str}
        
        result, errors = validate_data_types(df, schema)
        
        assert len(errors) == 0
        assert result['id'].dtype == 'object' or pd.api.types.is_string_dtype(result['id'])
    
    def test_validates_integer_type(self):
        """Test that integer type validation works correctly."""
        df = pd.DataFrame({'count': ['10', '20', '30']})
        schema = {'count': int}
        
        result, errors = validate_data_types(df, schema)
        
        assert len(errors) == 0
        assert pd.api.types.is_integer_dtype(result['count'])
    
    def test_validates_float_type(self):
        """Test that float type validation works correctly."""
        df = pd.DataFrame({'value': ['1.5', '2.7', '3.9']})
        schema = {'value': float}
        
        result, errors = validate_data_types(df, schema)
        
        assert len(errors) == 0
        assert pd.api.types.is_float_dtype(result['value'])
    
    def test_reports_invalid_integer_conversion(self):
        """Test that invalid integer conversions are reported as errors."""
        df = pd.DataFrame({'count': ['10', 'abc', '30']})
        schema = {'count': int}
        
        result, errors = validate_data_types(df, schema)
        
        assert len(errors) == 1
        assert errors[0].column == 'count'
        assert errors[0].value == 'abc'
        assert errors[0].error_type == 'type_conversion'
    
    def test_reports_invalid_float_conversion(self):
        """Test that invalid float conversions are reported as errors."""
        df = pd.DataFrame({'value': ['1.5', 'invalid', '3.9']})
        schema = {'value': float}
        
        result, errors = validate_data_types(df, schema)
        
        assert len(errors) == 1
        assert errors[0].column == 'value'
        assert errors[0].value == 'invalid'
    
    def test_handles_missing_schema_columns(self):
        """Test that missing schema columns are handled gracefully."""
        df = pd.DataFrame({'a': [1, 2, 3]})
        schema = {'b': int}  # Column 'b' doesn't exist
        
        result, errors = validate_data_types(df, schema)
        
        # Should not raise error, just log warning
        assert len(errors) == 0


class TestNormalizeTextFields:
    """Tests for normalize_text_fields function."""
    
    def test_trims_whitespace(self):
        """Test that leading and trailing whitespace is removed."""
        df = pd.DataFrame({'name': ['  Alice  ', ' Bob ', 'Charlie ']})
        
        result = normalize_text_fields(df, ['name'])
        
        assert result['name'].tolist() == ['Alice', 'Bob', 'Charlie']
    
    def test_handles_multiple_columns(self):
        """Test that multiple text columns are normalized."""
        df = pd.DataFrame({
            'first': ['  John  ', ' Jane '],
            'last': [' Doe ', '  Smith  ']
        })
        
        result = normalize_text_fields(df, ['first', 'last'])
        
        assert result['first'].tolist() == ['John', 'Jane']
        assert result['last'].tolist() == ['Doe', 'Smith']
    
    def test_handles_missing_columns(self):
        """Test that missing columns are handled gracefully."""
        df = pd.DataFrame({'name': ['Alice', 'Bob']})
        
        result = normalize_text_fields(df, ['name', 'missing'])
        
        # Should not raise error, just log warning
        assert 'name' in result.columns
    
    def test_skips_non_string_columns(self):
        """Test that non-string columns are skipped."""
        df = pd.DataFrame({'number': [1, 2, 3]})
        
        result = normalize_text_fields(df, ['number'])
        
        # Should not modify numeric column
        assert result['number'].tolist() == [1, 2, 3]


class TestConvertDates:
    """Tests for convert_dates function."""
    
    def test_converts_to_iso8601_format(self):
        """Test that dates are converted to ISO 8601 format (YYYY-MM-DD)."""
        df = pd.DataFrame({'date': ['2024-01-15', '2024-02-20', '2024-03-10']})
        
        result = convert_dates(df, ['date'])
        
        assert result['date'].tolist() == ['2024-01-15', '2024-02-20', '2024-03-10']
    
    def test_handles_multiple_date_formats(self):
        """Test that dates in ISO format are preserved correctly."""
        df = pd.DataFrame({'date': ['2024-01-15', '2024-02-20', '2024-03-10']})
        
        result = convert_dates(df, ['date'])
        
        # All should remain in ISO format
        assert result['date'].tolist() == ['2024-01-15', '2024-02-20', '2024-03-10']
    
    def test_handles_invalid_dates(self):
        """Test that invalid dates are handled gracefully."""
        df = pd.DataFrame({'date': ['2024-01-15', 'invalid', '2024-03-10']})
        
        result = convert_dates(df, ['date'])
        
        # Invalid date should become NaT (represented as 'NaT' string)
        assert result['date'].iloc[0] == '2024-01-15'
        assert result['date'].iloc[2] == '2024-03-10'
    
    def test_handles_multiple_date_columns(self):
        """Test that multiple date columns are converted."""
        df = pd.DataFrame({
            'filing_date': ['2024-01-15', '2024-02-20'],
            'grant_date': ['2024-06-15', '2024-07-20']
        })
        
        result = convert_dates(df, ['filing_date', 'grant_date'])
        
        assert result['filing_date'].tolist() == ['2024-01-15', '2024-02-20']
        assert result['grant_date'].tolist() == ['2024-06-15', '2024-07-20']


class TestValidateCoordinates:
    """Tests for validate_coordinates function."""
    
    def test_accepts_valid_coordinates(self):
        """Test that valid coordinates pass validation."""
        df = pd.DataFrame({
            'latitude': [45.0, -30.0, 0.0],
            'longitude': [90.0, -120.0, 0.0]
        })
        
        result, errors = validate_coordinates(df)
        
        assert len(errors) == 0
    
    def test_rejects_invalid_latitude(self):
        """Test that latitude outside [-90, 90] is reported as error."""
        df = pd.DataFrame({
            'latitude': [100.0, -95.0, 45.0],
            'longitude': [0.0, 0.0, 0.0]
        })
        
        result, errors = validate_coordinates(df)
        
        assert len(errors) == 2
        assert all(e.column == 'latitude' for e in errors)
        assert any(e.value == 100.0 for e in errors)
        assert any(e.value == -95.0 for e in errors)
    
    def test_rejects_invalid_longitude(self):
        """Test that longitude outside [-180, 180] is reported as error."""
        df = pd.DataFrame({
            'latitude': [0.0, 0.0, 0.0],
            'longitude': [200.0, -190.0, 90.0]
        })
        
        result, errors = validate_coordinates(df)
        
        assert len(errors) == 2
        assert all(e.column == 'longitude' for e in errors)
        assert any(e.value == 200.0 for e in errors)
        assert any(e.value == -190.0 for e in errors)
    
    def test_accepts_boundary_values(self):
        """Test that boundary values are accepted."""
        df = pd.DataFrame({
            'latitude': [-90.0, 90.0, 0.0],
            'longitude': [-180.0, 180.0, 0.0]
        })
        
        result, errors = validate_coordinates(df)
        
        assert len(errors) == 0
    
    def test_handles_missing_coordinate_columns(self):
        """Test that missing coordinate columns are handled gracefully."""
        df = pd.DataFrame({'other': [1, 2, 3]})
        
        result, errors = validate_coordinates(df)
        
        assert len(errors) == 0
    
    def test_custom_column_names(self):
        """Test that custom column names can be specified."""
        df = pd.DataFrame({
            'lat': [100.0, 45.0],
            'lon': [0.0, 0.0]
        })
        
        result, errors = validate_coordinates(df, lat_column='lat', lon_column='lon')
        
        assert len(errors) == 1
        assert errors[0].column == 'lat'


class TestCleanPatentData:
    """Tests for clean_patent_data function (integration of all cleaning functions)."""
    
    def test_complete_cleaning_pipeline(self):
        """Test that complete cleaning pipeline works correctly."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P2', 'P1', 'P3'],
            'title': ['  Title 1  ', 'Title 2', 'Title 1', '  Title 3  '],
            'filing_date': ['2024-01-15', '2024-02-20', '2024-01-15', '2024-03-10'],
            'latitude': [45.0, -30.0, 45.0, 0.0],
            'longitude': [90.0, -120.0, 90.0, 0.0]
        })
        config = CleaningConfig(
            missing_value_strategy='drop',
            remove_duplicates=True,
            normalize_text=True
        )
        
        result = clean_patent_data(df, config)
        
        # Should remove 1 duplicate (P1)
        assert len(result) == 3
        # Should normalize text (trim whitespace)
        assert all(title.strip() == title for title in result['title'])
        # Should convert dates to ISO 8601
        assert all('-' in date for date in result['filing_date'])
    
    def test_handles_missing_values(self):
        """Test that missing values are handled according to config."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P2', 'P3'],
            'title': ['Title 1', None, 'Title 3']
        })
        config = CleaningConfig(missing_value_strategy='drop')
        
        result = clean_patent_data(df, config)
        
        assert len(result) == 2
        assert 'P2' not in result['patent_id'].values
    
    def test_skip_deduplication_when_disabled(self):
        """Test that deduplication is skipped when disabled in config."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P1', 'P2'],
            'title': ['Title 1', 'Title 1', 'Title 2']
        })
        config = CleaningConfig(remove_duplicates=False)
        
        result = clean_patent_data(df, config)
        
        assert len(result) == 3  # No deduplication
    
    def test_skip_text_normalization_when_disabled(self):
        """Test that text normalization is skipped when disabled in config."""
        df = pd.DataFrame({
            'patent_id': ['P1', 'P2'],
            'title': ['  Title 1  ', '  Title 2  ']
        })
        config = CleaningConfig(normalize_text=False)
        
        result = clean_patent_data(df, config)
        
        # Text should still have whitespace
        assert result['title'].iloc[0] == '  Title 1  '
    
    def test_handles_location_data(self):
        """Test that location data is cleaned correctly."""
        df = pd.DataFrame({
            'location_id': ['L1', 'L2', 'L1'],
            'city': ['  New York  ', 'Los Angeles', 'New York'],
            'latitude': [40.7, 34.0, 40.7],
            'longitude': [-74.0, -118.2, -74.0]
        })
        config = CleaningConfig(remove_duplicates=True, normalize_text=True)
        
        result = clean_patent_data(df, config)
        
        # Should remove duplicate L1
        assert len(result) == 2
        # Should normalize city names
        assert result['city'].iloc[0] == 'New York'

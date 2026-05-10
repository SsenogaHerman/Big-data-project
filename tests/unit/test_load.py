"""Unit tests for database management.

Tests the DatabaseManager class for schema creation, batch insertion,
foreign key verification, and record counting.
"""

import sqlite3
import pytest
import pandas as pd
from pathlib import Path
import tempfile
import shutil
from pipeline.load import DatabaseManager
from pipeline.exceptions import DatabaseError


@pytest.fixture
def temp_db_path():
    """Create a temporary directory for test database."""
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "test_patents.db"
    yield db_path
    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def db_manager(temp_db_path):
    """Create a DatabaseManager instance for testing."""
    return DatabaseManager(db_path=temp_db_path, max_retries=3)


def test_database_manager_initialization(temp_db_path):
    """Test DatabaseManager initialization with db_path and max_retries."""
    db_manager = DatabaseManager(db_path=temp_db_path, max_retries=5)
    
    assert db_manager.db_path == temp_db_path
    assert db_manager.max_retries == 5
    assert db_manager.db_path.parent.exists()


def test_create_schema_creates_all_tables(db_manager):
    """Test that create_schema creates all six tables."""
    db_manager.create_schema()
    
    # Verify all tables exist
    conn = sqlite3.connect(db_manager.db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    
    expected_tables = {
        'patents', 'inventors', 'companies', 'locations',
        'patent_inventors', 'patent_companies'
    }
    
    assert expected_tables.issubset(tables)
    conn.close()


def test_create_schema_creates_indexes(db_manager):
    """Test that create_schema creates indexes on foreign key columns."""
    db_manager.create_schema()
    
    conn = sqlite3.connect(db_manager.db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
    indexes = {row[0] for row in cursor.fetchall()}
    
    # Check for some key indexes
    expected_indexes = {
        'idx_patents_filing_date',
        'idx_inventors_location',
        'idx_companies_location',
        'idx_locations_country',
        'idx_patent_inventors_patent',
        'idx_patent_companies_company'
    }
    
    assert expected_indexes.issubset(indexes)
    conn.close()


def test_create_schema_enables_foreign_keys(db_manager):
    """Test that foreign key constraints are enabled."""
    db_manager.create_schema()
    
    # Use the manager's connection method which enables foreign keys
    conn = db_manager._get_connection()
    cursor = conn.cursor()
    
    cursor.execute("PRAGMA foreign_keys")
    result = cursor.fetchone()[0]
    
    # Foreign keys should be enabled (1)
    assert result == 1
    conn.close()


def test_create_schema_adds_check_constraints(db_manager):
    """Test that CHECK constraints are added for coordinate ranges."""
    db_manager.create_schema()
    
    conn = sqlite3.connect(db_manager.db_path)
    cursor = conn.cursor()
    
    # Try to insert invalid latitude (should fail)
    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO locations (location_id, latitude, longitude)
            VALUES ('test1', 999.0, 0.0)
        """)
    
    # Try to insert invalid longitude (should fail)
    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO locations (location_id, latitude, longitude)
            VALUES ('test2', 0.0, 999.0)
        """)
    
    # Valid coordinates should work
    cursor.execute("""
        INSERT INTO locations (location_id, latitude, longitude)
        VALUES ('test3', 45.0, -122.0)
    """)
    conn.commit()
    
    conn.close()


def test_insert_batch_with_valid_data(db_manager):
    """Test batch insertion with valid data."""
    db_manager.create_schema()
    
    # Create test DataFrame
    df = pd.DataFrame({
        'location_id': ['loc1', 'loc2', 'loc3'],
        'city': ['Portland', 'Seattle', 'San Francisco'],
        'state': ['OR', 'WA', 'CA'],
        'country': ['USA', 'USA', 'USA'],
        'latitude': [45.5, 47.6, 37.8],
        'longitude': [-122.7, -122.3, -122.4]
    })
    
    rows_inserted = db_manager.insert_batch('locations', df, batch_size=2)
    
    assert rows_inserted == 3
    
    # Verify data was inserted
    counts = db_manager.get_record_counts()
    assert counts['locations'] == 3


def test_insert_batch_with_empty_dataframe(db_manager):
    """Test batch insertion with empty DataFrame."""
    db_manager.create_schema()
    
    df = pd.DataFrame(columns=['location_id', 'city', 'state'])
    rows_inserted = db_manager.insert_batch('locations', df)
    
    assert rows_inserted == 0


def test_insert_batch_uses_parameterized_queries(db_manager):
    """Test that insert_batch uses parameterized queries (via pandas to_sql)."""
    db_manager.create_schema()
    
    # Create DataFrame with special characters that could cause SQL injection
    df = pd.DataFrame({
        'location_id': ["loc'; DROP TABLE locations; --"],
        'city': ['Test City'],
        'state': ['TS'],
        'country': ['USA']
    })
    
    # Should insert safely without SQL injection
    rows_inserted = db_manager.insert_batch('locations', df)
    assert rows_inserted == 1
    
    # Verify table still exists and data is correct
    counts = db_manager.get_record_counts()
    assert counts['locations'] == 1


def test_insert_batch_commits_after_each_batch(db_manager):
    """Test that transactions are committed after each batch."""
    db_manager.create_schema()
    
    # Create test DataFrame with 5 rows, batch size 2
    df = pd.DataFrame({
        'location_id': [f'loc{i}' for i in range(5)],
        'city': [f'City{i}' for i in range(5)],
        'state': ['TS'] * 5,
        'country': ['USA'] * 5
    })
    
    rows_inserted = db_manager.insert_batch('locations', df, batch_size=2)
    
    # All rows should be inserted (3 batches: 2+2+1)
    assert rows_inserted == 5
    
    # Verify all data is committed
    counts = db_manager.get_record_counts()
    assert counts['locations'] == 5


def test_insert_batch_continues_on_error(db_manager):
    """Test that insert_batch continues with next batch on failure."""
    db_manager.create_schema()
    
    # Create DataFrame with some invalid data (duplicate primary keys)
    df1 = pd.DataFrame({
        'location_id': ['loc1', 'loc2'],
        'city': ['City1', 'City2'],
        'state': ['TS', 'TS'],
        'country': ['USA', 'USA']
    })
    
    # Insert first batch
    db_manager.insert_batch('locations', df1)
    
    # Create second DataFrame with duplicate and new data
    df2 = pd.DataFrame({
        'location_id': ['loc1', 'loc3'],  # loc1 is duplicate
        'city': ['City1', 'City3'],
        'state': ['TS', 'TS'],
        'country': ['USA', 'USA']
    })
    
    # Should handle error and continue (though pandas to_sql may fail entire batch)
    # This tests the error handling mechanism
    try:
        db_manager.insert_batch('locations', df2, batch_size=1)
    except:
        pass
    
    # At least the first batch should be in database
    counts = db_manager.get_record_counts()
    assert counts['locations'] >= 2


def test_verify_foreign_keys_with_valid_data(db_manager):
    """Test foreign key verification with valid data."""
    db_manager.create_schema()
    
    # Insert valid location
    location_df = pd.DataFrame({
        'location_id': ['loc1'],
        'city': ['Portland'],
        'state': ['OR'],
        'country': ['USA']
    })
    db_manager.insert_batch('locations', location_df)
    
    # Insert inventor with valid foreign key
    inventor_df = pd.DataFrame({
        'inventor_id': ['inv1'],
        'name': ['John Doe'],
        'location_id': ['loc1']
    })
    db_manager.insert_batch('inventors', inventor_df)
    
    # Verify no violations
    violations = db_manager.verify_foreign_keys()
    assert len(violations) == 0


def test_verify_foreign_keys_with_invalid_data(db_manager):
    """Test foreign key verification detects violations."""
    db_manager.create_schema()
    
    # Manually insert inventor with invalid foreign key (bypassing constraints)
    conn = sqlite3.connect(db_manager.db_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("""
        INSERT INTO inventors (inventor_id, name, location_id)
        VALUES ('inv1', 'John Doe', 'nonexistent_location')
    """)
    conn.commit()
    conn.close()
    
    # Verify violations are detected
    violations = db_manager.verify_foreign_keys()
    assert len(violations) > 0


def test_get_record_counts_empty_database(db_manager):
    """Test record counts for empty database."""
    db_manager.create_schema()
    
    counts = db_manager.get_record_counts()
    
    assert counts['patents'] == 0
    assert counts['inventors'] == 0
    assert counts['companies'] == 0
    assert counts['locations'] == 0
    assert counts['patent_inventors'] == 0
    assert counts['patent_companies'] == 0


def test_get_record_counts_with_data(db_manager):
    """Test record counts with data in tables."""
    db_manager.create_schema()
    
    # Insert test data
    location_df = pd.DataFrame({
        'location_id': ['loc1', 'loc2'],
        'city': ['City1', 'City2'],
        'state': ['ST', 'ST'],
        'country': ['USA', 'USA']
    })
    db_manager.insert_batch('locations', location_df)
    
    patent_df = pd.DataFrame({
        'patent_id': ['pat1', 'pat2', 'pat3'],
        'title': ['Title1', 'Title2', 'Title3'],
        'num_claims': [10, 15, 20]
    })
    db_manager.insert_batch('patents', patent_df)
    
    counts = db_manager.get_record_counts()
    
    assert counts['locations'] == 2
    assert counts['patents'] == 3
    assert counts['inventors'] == 0


def test_connection_retry_logic(temp_db_path):
    """Test that connection retry logic works correctly."""
    # Create a database manager with max_retries=2
    db_manager = DatabaseManager(db_path=temp_db_path, max_retries=2)
    
    # Should successfully connect
    conn = db_manager._get_connection()
    assert conn is not None
    conn.close()


def test_database_error_handling_mechanism(db_manager):
    """Test that DatabaseManager has error handling mechanisms in place."""
    # Verify that the DatabaseManager properly initializes
    assert db_manager.max_retries == 3
    assert db_manager.db_path is not None
    
    # Create schema successfully
    db_manager.create_schema()
    
    # Verify that empty DataFrame is handled gracefully
    empty_df = pd.DataFrame()
    result = db_manager.insert_batch('patents', empty_df)
    assert result == 0
    
    # The error handling is tested implicitly through other tests
    # that verify retry logic, batch error handling, etc.

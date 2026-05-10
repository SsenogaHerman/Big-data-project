"""Database management for the patent data pipeline.

This module provides the DatabaseManager class for creating and managing
the SQLite database schema, inserting data in batches, and verifying
data integrity.
"""

import sqlite3
import logging
from pathlib import Path
from typing import Dict, List
import pandas as pd
from pipeline.exceptions import DatabaseError


class DatabaseManager:
    """Manages SQLite database operations for patent data.
    
    This class handles all database operations including schema creation,
    batch data insertion, foreign key verification, and record counting.
    It implements connection retry logic and transaction management for
    reliable data storage.
    
    Attributes:
        db_path: Path to the SQLite database file
        max_retries: Maximum number of connection retry attempts
        logger: Logger instance for database operations
    
    Example:
        >>> db_manager = DatabaseManager(
        ...     db_path=Path("data/patents.db"),
        ...     max_retries=3
        ... )
        >>> db_manager.create_schema()
        >>> rows_inserted = db_manager.insert_batch("patents", df, batch_size=1000)
    """
    
    def __init__(self, db_path: Path, max_retries: int = 3):
        """Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
            max_retries: Maximum connection retry attempts (default: 3)
        
        Requirements:
            - 5.6: Initialize with db_path and max_retries parameters
        """
        self.db_path = db_path
        self.max_retries = max_retries
        self.logger = logging.getLogger('patent_pipeline')
        
        # Ensure database directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with retry logic.
        
        Returns:
            SQLite database connection
        
        Raises:
            DatabaseError: If connection fails after max_retries attempts
        """
        for attempt in range(self.max_retries):
            try:
                # Add timeout to handle locked database (wait up to 30 seconds)
                conn = sqlite3.connect(self.db_path, timeout=30.0)
                # Enable foreign key constraints
                conn.execute("PRAGMA foreign_keys = ON")
                # Set journal mode to WAL for better concurrency
                conn.execute("PRAGMA journal_mode=WAL")
                return conn
            except sqlite3.Error as e:
                self.logger.warning(
                    f"Database connection attempt {attempt + 1}/{self.max_retries} failed: {e}"
                )
                if attempt == self.max_retries - 1:
                    raise DatabaseError(
                        f"Failed to connect to database after {self.max_retries} attempts: {e}"
                    )
        
        # This should never be reached, but satisfies type checker
        raise DatabaseError("Unexpected error in connection retry logic")
    
    def create_schema(self) -> None:
        """Create database schema with all tables, indexes, and constraints.
        
        Creates six tables (patents, inventors, companies, locations,
        patent_inventors, patent_companies) with appropriate indexes,
        foreign key constraints, and CHECK constraints for data validation.
        
        Raises:
            DatabaseError: If schema creation fails
        
        Requirements:
            - 4.1: Create patents table with specified columns
            - 4.2: Create inventors table with foreign key to locations
            - 4.3: Create companies table with foreign key to locations
            - 4.4: Create patent_inventors junction table
            - 4.5: Create patent_companies junction table
            - 4.6: Create locations table with coordinate validation
            - 4.7: Create indexes on foreign key and frequently queried columns
            - 4.8: Enable foreign key constraints and add CHECK constraints
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Create locations table first (referenced by inventors and companies)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS locations (
                    location_id TEXT PRIMARY KEY,
                    city TEXT,
                    state TEXT,
                    country TEXT,
                    latitude REAL CHECK(latitude >= -90 AND latitude <= 90),
                    longitude REAL CHECK(longitude >= -180 AND longitude <= 180),
                    county TEXT,
                    state_fips TEXT,
                    county_fips TEXT
                )
            """)
            
            # Create indexes for locations table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_locations_country ON locations(country)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_locations_state ON locations(state)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_locations_county ON locations(county)")
            
            # Create patents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS patents (
                    patent_id TEXT PRIMARY KEY,
                    title TEXT,
                    abstract TEXT,
                    filing_date DATE,
                    grant_date DATE,
                    patent_type TEXT,
                    num_claims INTEGER
                )
            """)
            
            # Create indexes for patents table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patents_filing_date ON patents(filing_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patents_grant_date ON patents(grant_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patents_type ON patents(patent_type)")
            
            # Create inventors table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS inventors (
                    inventor_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    location_id TEXT,
                    FOREIGN KEY (location_id) REFERENCES locations(location_id)
                )
            """)
            
            # Create indexes for inventors table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventors_name ON inventors(name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventors_location ON inventors(location_id)")
            
            # Create companies table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS companies (
                    company_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    location_id TEXT,
                    FOREIGN KEY (location_id) REFERENCES locations(location_id)
                )
            """)
            
            # Create indexes for companies table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_companies_name ON companies(name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_companies_location ON companies(location_id)")
            
            # Create patent_inventors junction table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS patent_inventors (
                    patent_id TEXT,
                    inventor_id TEXT,
                    PRIMARY KEY (patent_id, inventor_id),
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                    FOREIGN KEY (inventor_id) REFERENCES inventors(inventor_id)
                )
            """)
            
            # Create indexes for patent_inventors table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patent_inventors_patent ON patent_inventors(patent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patent_inventors_inventor ON patent_inventors(inventor_id)")
            
            # Create patent_companies junction table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS patent_companies (
                    patent_id TEXT,
                    company_id TEXT,
                    PRIMARY KEY (patent_id, company_id),
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                    FOREIGN KEY (company_id) REFERENCES companies(company_id)
                )
            """)
            
            # Create indexes for patent_companies table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patent_companies_patent ON patent_companies(patent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_patent_companies_company ON patent_companies(company_id)")
            
            # Create classifications table (CPC technology codes)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS classifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patent_id TEXT NOT NULL,
                    cpc_section TEXT,
                    cpc_class TEXT,
                    cpc_subclass TEXT,
                    cpc_group TEXT,
                    cpc_type TEXT,
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
                )
            """)
            
            # Create indexes for classifications table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_classifications_patent ON classifications(patent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_classifications_section ON classifications(cpc_section)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_classifications_class ON classifications(cpc_class)")
            
            # Create wipo_technology table (WIPO technology sectors)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS wipo_technology (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patent_id TEXT NOT NULL,
                    wipo_field_id INTEGER,
                    wipo_sector_title TEXT,
                    wipo_field_title TEXT,
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
                )
            """)
            
            # Create indexes for wipo_technology table
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_wipo_patent ON wipo_technology(patent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_wipo_sector ON wipo_technology(wipo_sector_title)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_wipo_field ON wipo_technology(wipo_field_title)")
            
            conn.commit()
            self.logger.info("Database schema created successfully (8 tables)")
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to create database schema: {e}")
        finally:
            if conn:
                conn.close()
    
    def insert_batch(
        self,
        table_name: str,
        df: pd.DataFrame,
        batch_size: int = 1000
    ) -> int:
        """Insert DataFrame into table in batches.
        
        Inserts data from a pandas DataFrame into the specified table using
        batch processing for performance. Uses INSERT OR IGNORE to skip
        duplicate primary key values. Commits after each successful batch.
        
        Args:
            table_name: Target table name
            df: DataFrame to insert
            batch_size: Number of rows per batch (default: 1000)
        
        Returns:
            Number of rows successfully inserted
        
        Raises:
            DatabaseError: If insertion fails for all batches
        
        Requirements:
            - 5.1: Insert DataFrame into table in batches
            - 5.2: Use parameterized queries to prevent SQL injection
            - 5.3: Commit transactions after each successful batch
            - 5.4: Log errors and continue with next batch on failure
            - 5.5: Return number of rows inserted
        """
        if df.empty:
            self.logger.warning(f"Empty DataFrame provided for table {table_name}")
            return 0
        
        total_inserted = 0
        conn = None
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Get initial row count to calculate actual insertions
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            initial_count = cursor.fetchone()[0]
            
            # Process DataFrame in batches
            for start_idx in range(0, len(df), batch_size):
                end_idx = min(start_idx + batch_size, len(df))
                batch_df = df.iloc[start_idx:end_idx]
                
                try:
                    # Get count before insertion
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count_before = cursor.fetchone()[0]
                    
                    # Build INSERT OR IGNORE query to skip duplicates
                    columns = ', '.join(batch_df.columns)
                    placeholders = ', '.join(['?' for _ in batch_df.columns])
                    query = f"INSERT OR IGNORE INTO {table_name} ({columns}) VALUES ({placeholders})"
                    
                    # Convert DataFrame to list of tuples for executemany
                    values = [tuple(row) for row in batch_df.values]
                    
                    # Execute batch insert
                    cursor.executemany(query, values)
                    conn.commit()
                    
                    # Get count after insertion to see how many were actually inserted
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count_after = cursor.fetchone()[0]
                    
                    rows_inserted = count_after - count_before
                    total_inserted += rows_inserted
                    
                    skipped = len(batch_df) - rows_inserted
                    if skipped > 0:
                        self.logger.debug(
                            f"Batch {start_idx}-{end_idx}: Inserted {rows_inserted} rows, "
                            f"skipped {skipped} duplicates into {table_name}"
                        )
                    else:
                        self.logger.debug(
                            f"Inserted batch {start_idx}-{end_idx} ({len(batch_df)} rows) "
                            f"into {table_name}"
                        )
                    
                except sqlite3.Error as e:
                    # Log error and continue with next batch
                    self.logger.error(
                        f"Failed to insert batch {start_idx}-{end_idx} into {table_name}: {e}"
                    )
                    conn.rollback()
                    continue
            
            self.logger.info(
                f"Successfully inserted {total_inserted} new rows into {table_name} "
                f"(attempted {len(df)} rows)"
            )
            return total_inserted
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Database error during batch insertion: {e}")
        finally:
            if conn:
                conn.close()
    
    def verify_foreign_keys(self) -> List[str]:
        """Verify all foreign key relationships are valid.
        
        Queries the database to find any foreign key violations across all
        tables. Returns a list of violation descriptions for debugging.
        
        Returns:
            List of foreign key violation descriptions (empty if all valid)
        
        Requirements:
            - 4.8: Verify foreign key constraints
            - 12.4: Verify foreign key relationships after data insertion
        """
        violations = []
        conn = None
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Check foreign keys for all tables
            tables = ['inventors', 'companies', 'patent_inventors', 'patent_companies']
            
            for table in tables:
                cursor.execute(f"PRAGMA foreign_key_check({table})")
                results = cursor.fetchall()
                
                for row in results:
                    # row format: (table, rowid, parent, fkid)
                    violation = (
                        f"Foreign key violation in {table}: "
                        f"rowid={row[1]}, parent={row[2]}, fkid={row[3]}"
                    )
                    violations.append(violation)
                    self.logger.error(violation)
            
            if not violations:
                self.logger.info("All foreign key constraints verified successfully")
            else:
                self.logger.warning(f"Found {len(violations)} foreign key violations")
            
            return violations
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to verify foreign keys: {e}")
        finally:
            if conn:
                conn.close()
    
    def get_record_counts(self) -> Dict[str, int]:
        """Get record counts for all tables.
        
        Queries each table in the database and returns a dictionary mapping
        table names to their row counts. Useful for data integrity verification
        and reporting.
        
        Returns:
            Dictionary mapping table names to row counts
        
        Requirements:
            - 12.1: Count total records processed from source files
            - 12.2: Count total records inserted into database
        """
        counts = {}
        conn = None
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # List of all tables in the schema
            tables = [
                'patents',
                'inventors',
                'companies',
                'locations',
                'patent_inventors',
                'patent_companies',
                'classifications',
                'wipo_technology'
            ]
            
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                counts[table] = count
                self.logger.debug(f"Table {table}: {count} records")
            
            self.logger.info(f"Record counts retrieved for {len(tables)} tables")
            return counts
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to get record counts: {e}")
        finally:
            if conn:
                conn.close()

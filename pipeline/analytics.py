"""Analytics module for patent data queries.

This module provides the AnalyticsEngine class for executing SQL queries
on the patent database and generating insights about inventors, companies,
patents, and geographic trends.
"""

import logging
import sqlite3
from pathlib import Path
from typing import Optional, Dict, Any, List
import pandas as pd
from pipeline.exceptions import DatabaseError


logger = logging.getLogger('patent_pipeline')


class AnalyticsEngine:
    """Executes analytical queries on the patent database.
    
    This class provides methods for common analytical queries including:
    - Top N rankings (inventors, companies, countries)
    - Time-series analysis (patent trends by year)
    - Geographic filtering (patents by location)
    - Custom SQL query execution
    
    Attributes:
        db_path: Path to the SQLite database file
        
    Example:
        >>> engine = AnalyticsEngine(Path("data/patents.db"))
        >>> top_inventors = engine.top_inventors(n=10)
        >>> print(top_inventors)
    """
    
    def __init__(self, db_path: Path):
        """Initialize analytics engine.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.logger = logging.getLogger('patent_pipeline')
        
        # Verify database exists
        if not self.db_path.exists():
            raise DatabaseError(f"Database not found: {self.db_path}")
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection.
        
        Returns:
            SQLite database connection
            
        Raises:
            DatabaseError: If connection fails
        """
        try:
            conn = sqlite3.connect(self.db_path)
            return conn
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to connect to database: {e}")
    
    def execute_query(self, query: str, params: Optional[tuple] = None) -> pd.DataFrame:
        """Execute SQL query and return results as DataFrame.
        
        Args:
            query: SQL query string
            params: Optional query parameters for parameterized queries
            
        Returns:
            DataFrame with query results
            
        Raises:
            DatabaseError: If query execution fails
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents.db"))
            >>> df = engine.execute_query("SELECT * FROM patents LIMIT 10")
        """
        conn = None
        try:
            conn = self._get_connection()
            
            if params:
                df = pd.read_sql_query(query, conn, params=params)
            else:
                df = pd.read_sql_query(query, conn)
            
            self.logger.debug(f"Query executed successfully, returned {len(df)} rows")
            return df
            
        except sqlite3.Error as e:
            error_msg = f"Query execution failed: {e}"
            self.logger.error(error_msg)
            raise DatabaseError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error during query execution: {e}"
            self.logger.error(error_msg)
            raise DatabaseError(error_msg)
        finally:
            if conn:
                conn.close()
    
    def top_inventors(self, n: int = 10) -> pd.DataFrame:
        """Get top N inventors by patent count.
        
        Args:
            n: Number of top inventors to return (default: 10)
            
        Returns:
            DataFrame with columns: inventor_id, name, patent_count
            Sorted by patent_count descending
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents.db"))
            >>> top_10 = engine.top_inventors(n=10)
        """
        query = """
            SELECT 
                i.inventor_id,
                i.name,
                COUNT(DISTINCT pi.patent_id) as patent_count
            FROM inventors i
            INNER JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
            GROUP BY i.inventor_id, i.name
            ORDER BY patent_count DESC
            LIMIT ?
        """
        
        self.logger.info(f"Querying top {n} inventors by patent count")
        return self.execute_query(query, params=(n,))
    
    def top_companies(self, n: int = 10) -> pd.DataFrame:
        """Get top N companies by patent count.
        
        Args:
            n: Number of top companies to return (default: 10)
            
        Returns:
            DataFrame with columns: company_id, name, patent_count
            Sorted by patent_count descending
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents.db"))
            >>> top_10 = engine.top_companies(n=10)
        """
        query = """
            SELECT 
                c.company_id,
                c.name,
                COUNT(DISTINCT pc.patent_id) as patent_count
            FROM companies c
            INNER JOIN patent_companies pc ON c.company_id = pc.company_id
            GROUP BY c.company_id, c.name
            ORDER BY patent_count DESC
            LIMIT ?
        """
        
        self.logger.info(f"Querying top {n} companies by patent count")
        return self.execute_query(query, params=(n,))
    
    def top_countries(self, n: int = 10) -> pd.DataFrame:
        """Get top N countries by patent count.
        
        Args:
            n: Number of top countries to return (default: 10)
            
        Returns:
            DataFrame with columns: country, patent_count
            Sorted by patent_count descending
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents.db"))
            >>> top_10 = engine.top_countries(n=10)
        """
        query = """
            SELECT 
                l.country,
                COUNT(DISTINCT pi.patent_id) as patent_count
            FROM locations l
            INNER JOIN inventors i ON l.location_id = i.location_id
            INNER JOIN patent_inventors pi ON i.inventor_id = pi.inventor_id
            WHERE l.country IS NOT NULL
            GROUP BY l.country
            ORDER BY patent_count DESC
            LIMIT ?
        """
        
        self.logger.info(f"Querying top {n} countries by patent count")
        return self.execute_query(query, params=(n,))
    
    def patent_trends_by_year(
        self, 
        start_year: Optional[int] = None, 
        end_year: Optional[int] = None
    ) -> pd.DataFrame:
        """Get patent trends by year.
        
        Args:
            start_year: Optional start year filter (inclusive)
            end_year: Optional end year filter (inclusive)
            
        Returns:
            DataFrame with columns: year, patent_count
            Sorted by year ascending
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents.db"))
            >>> trends = engine.patent_trends_by_year(start_year=2010, end_year=2020)
        """
        # Build query with optional year filters
        query = """
            SELECT 
                CAST(strftime('%Y', filing_date) AS INTEGER) as year,
                COUNT(*) as patent_count
            FROM patents
            WHERE filing_date IS NOT NULL
        """
        
        params = []
        
        if start_year is not None:
            query += " AND CAST(strftime('%Y', filing_date) AS INTEGER) >= ?"
            params.append(start_year)
        
        if end_year is not None:
            query += " AND CAST(strftime('%Y', filing_date) AS INTEGER) <= ?"
            params.append(end_year)
        
        query += """
            GROUP BY year
            ORDER BY year ASC
        """
        
        year_range = f"{start_year or 'all'} to {end_year or 'all'}"
        self.logger.info(f"Querying patent trends by year ({year_range})")
        
        if params:
            return self.execute_query(query, params=tuple(params))
        else:
            return self.execute_query(query)
    
    def patents_by_location(
        self,
        country: Optional[str] = None,
        state: Optional[str] = None,
        county: Optional[str] = None
    ) -> pd.DataFrame:
        """Get patents filtered by geographic location.
        
        Args:
            country: Optional country filter
            state: Optional state filter
            county: Optional county filter
            
        Returns:
            DataFrame with columns: patent_id, title, country, state, county
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents.db"))
            >>> us_patents = engine.patents_by_location(country="United States")
            >>> ca_patents = engine.patents_by_location(country="United States", state="California")
        """
        # Build query with optional location filters
        query = """
            SELECT DISTINCT
                p.patent_id,
                p.title,
                l.country,
                l.state,
                l.county
            FROM patents p
            INNER JOIN patent_inventors pi ON p.patent_id = pi.patent_id
            INNER JOIN inventors i ON pi.inventor_id = i.inventor_id
            INNER JOIN locations l ON i.location_id = l.location_id
            WHERE 1=1
        """
        
        params = []
        filters = []
        
        if country is not None:
            query += " AND l.country = ?"
            params.append(country)
            filters.append(f"country={country}")
        
        if state is not None:
            query += " AND l.state = ?"
            params.append(state)
            filters.append(f"state={state}")
        
        if county is not None:
            query += " AND l.county = ?"
            params.append(county)
            filters.append(f"county={county}")
        
        query += " ORDER BY p.patent_id"
        
        filter_str = ", ".join(filters) if filters else "no filters"
        self.logger.info(f"Querying patents by location ({filter_str})")
        
        if params:
            return self.execute_query(query, params=tuple(params))
        else:
            return self.execute_query(query)
    
    def get_database_stats(self) -> Dict[str, int]:
        """Get statistics about the database.
        
        Returns:
            Dictionary with table names and record counts
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents.db"))
            >>> stats = engine.get_database_stats()
            >>> print(f"Total patents: {stats['patents']}")
        """
        tables = ['patents', 'inventors', 'companies', 'locations', 
                  'patent_inventors', 'patent_companies']
        
        stats = {}
        
        for table in tables:
            query = f"SELECT COUNT(*) as count FROM {table}"
            result = self.execute_query(query)
            stats[table] = int(result['count'].iloc[0])
        
        self.logger.info("Retrieved database statistics")
        return stats
    
    def technology_sector_trends(
        self,
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        top_n_sectors: Optional[int] = None
    ) -> pd.DataFrame:
        """Get technology sector trends over time (Q8).
        
        Analyzes patent counts by WIPO technology sector over years to identify
        which sectors are growing fastest. Can filter by year range and limit
        to top N sectors.
        
        Args:
            start_year: Optional start year filter (inclusive)
            end_year: Optional end year filter (inclusive)
            top_n_sectors: Optional limit to top N sectors by total patent count
            
        Returns:
            DataFrame with columns: wipo_sector_title, year, patent_count, yoy_growth_rate
            Sorted by sector and year
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents_mapped.db"))
            >>> trends = engine.technology_sector_trends(start_year=2010, end_year=2020)
            >>> print(trends.head())
        """
        # Build query with optional filters
        query = """
            WITH sector_year_counts AS (
                SELECT 
                    w.wipo_sector_title,
                    CAST(strftime('%Y', p.filing_date) AS INTEGER) as year,
                    COUNT(DISTINCT p.patent_id) as patent_count
                FROM wipo_technology w
                INNER JOIN patents p ON w.patent_id = p.patent_id
                WHERE p.filing_date IS NOT NULL
                    AND w.wipo_sector_title IS NOT NULL
        """
        
        params = []
        
        if start_year is not None:
            query += " AND CAST(strftime('%Y', p.filing_date) AS INTEGER) >= ?"
            params.append(start_year)
        
        if end_year is not None:
            query += " AND CAST(strftime('%Y', p.filing_date) AS INTEGER) <= ?"
            params.append(end_year)
        
        query += """
                GROUP BY w.wipo_sector_title, year
            ),
            sector_totals AS (
                SELECT 
                    wipo_sector_title,
                    SUM(patent_count) as total_patents
                FROM sector_year_counts
                GROUP BY wipo_sector_title
            ),
            ranked_sectors AS (
                SELECT 
                    syc.wipo_sector_title,
                    syc.year,
                    syc.patent_count,
                    st.total_patents,
                    LAG(syc.patent_count, 1) OVER (
                        PARTITION BY syc.wipo_sector_title 
                        ORDER BY syc.year
                    ) as prev_year_count
                FROM sector_year_counts syc
                INNER JOIN sector_totals st ON syc.wipo_sector_title = st.wipo_sector_title
        """
        
        if top_n_sectors is not None:
            query += """
                WHERE st.total_patents IN (
                    SELECT total_patents 
                    FROM sector_totals 
                    ORDER BY total_patents DESC 
                    LIMIT ?
                )
            """
            params.append(top_n_sectors)
        
        query += """
            )
            SELECT 
                wipo_sector_title,
                year,
                patent_count,
                CASE 
                    WHEN prev_year_count IS NULL OR prev_year_count = 0 THEN NULL
                    ELSE ROUND(
                        ((patent_count - prev_year_count) * 100.0 / prev_year_count), 
                        2
                    )
                END as yoy_growth_rate
            FROM ranked_sectors
            ORDER BY wipo_sector_title, year
        """
        
        year_range = f"{start_year or 'all'} to {end_year or 'all'}"
        sector_limit = f"top {top_n_sectors}" if top_n_sectors else "all"
        self.logger.info(
            f"Querying technology sector trends ({year_range}, {sector_limit} sectors)"
        )
        
        if params:
            return self.execute_query(query, params=tuple(params))
        else:
            return self.execute_query(query)
    
    def emerging_technologies(
        self,
        growth_threshold: float = 20.0,
        min_patents: int = 100,
        year: Optional[int] = None
    ) -> pd.DataFrame:
        """Detect emerging technologies with high growth rates (Q17).
        
        Identifies CPC technology classes that show rapid year-over-year growth,
        indicating emerging or hot technology areas. Filters by minimum patent
        count to avoid noise from small classes.
        
        Args:
            growth_threshold: Minimum YoY growth rate percentage (default: 20%)
            min_patents: Minimum patent count in current year (default: 100)
            year: Optional specific year to analyze (default: most recent year)
            
        Returns:
            DataFrame with columns: cpc_class, cpc_section, year, patent_count, 
                                   prev_year_count, yoy_growth_rate
            Sorted by growth rate descending
            
        Example:
            >>> engine = AnalyticsEngine(Path("data/patents_mapped.db"))
            >>> emerging = engine.emerging_technologies(growth_threshold=25.0)
            >>> print(emerging.head(10))
        """
        # Build query to find high-growth technology classes
        query = """
            WITH class_year_counts AS (
                SELECT 
                    c.cpc_class,
                    c.cpc_section,
                    CAST(strftime('%Y', p.filing_date) AS INTEGER) as year,
                    COUNT(DISTINCT p.patent_id) as patent_count
                FROM classifications c
                INNER JOIN patents p ON c.patent_id = p.patent_id
                WHERE p.filing_date IS NOT NULL
                    AND c.cpc_class IS NOT NULL
                GROUP BY c.cpc_class, c.cpc_section, year
            ),
            class_growth AS (
                SELECT 
                    cpc_class,
                    cpc_section,
                    year,
                    patent_count,
                    LAG(patent_count, 1) OVER (
                        PARTITION BY cpc_class 
                        ORDER BY year
                    ) as prev_year_count,
                    CASE 
                        WHEN LAG(patent_count, 1) OVER (
                            PARTITION BY cpc_class 
                            ORDER BY year
                        ) IS NULL OR LAG(patent_count, 1) OVER (
                            PARTITION BY cpc_class 
                            ORDER BY year
                        ) = 0 THEN NULL
                        ELSE ROUND(
                            ((patent_count - LAG(patent_count, 1) OVER (
                                PARTITION BY cpc_class 
                                ORDER BY year
                            )) * 100.0 / LAG(patent_count, 1) OVER (
                                PARTITION BY cpc_class 
                                ORDER BY year
                            )), 
                            2
                        )
                    END as yoy_growth_rate
                FROM class_year_counts
            )
            SELECT 
                cpc_class,
                cpc_section,
                year,
                patent_count,
                prev_year_count,
                yoy_growth_rate
            FROM class_growth
            WHERE yoy_growth_rate IS NOT NULL
                AND yoy_growth_rate >= ?
                AND patent_count >= ?
        """
        
        params = [growth_threshold, min_patents]
        
        if year is not None:
            query += " AND year = ?"
            params.append(year)
        
        query += """
            ORDER BY yoy_growth_rate DESC, patent_count DESC
        """
        
        year_filter = f"year {year}" if year else "all years"
        self.logger.info(
            f"Detecting emerging technologies ({year_filter}, "
            f"growth >= {growth_threshold}%, min patents >= {min_patents})"
        )
        
        return self.execute_query(query, params=tuple(params))

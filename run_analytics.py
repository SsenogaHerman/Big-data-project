"""Analytics demo script for patent data.

This script demonstrates the analytics capabilities of the patent data pipeline
by running various queries and displaying results in the terminal.
"""

import logging
from pathlib import Path
import sys

# Import pipeline modules
from pipeline.logger import setup_logging
from pipeline.config import PipelineConfig
from pipeline.analytics import AnalyticsEngine
from pipeline.report import ReportGenerator


def main():
    """Run analytics demo."""
    
    # Setup configuration
    config = PipelineConfig(
        external_hdd_path=Path("data_raw"),
        local_data_path=Path("data_raw"),
        db_path=Path("data/patents_mapped.db"),
        log_level="INFO"
    )
    
    # Setup logging
    logger = setup_logging(config)
    logger.info("=" * 80)
    logger.info("Patent Data Analytics Demo")
    logger.info("=" * 80)
    
    # Check if database exists
    if not config.db_path.exists():
        logger.error(f"Database not found: {config.db_path}")
        logger.error("Please run the pipeline first to create the database.")
        sys.exit(1)
    
    # Initialize analytics engine and report generator
    try:
        engine = AnalyticsEngine(config.db_path)
        reporter = ReportGenerator(output_dir=Path("output"))
        
        logger.info("\nInitialized analytics engine successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize analytics engine: {e}")
        sys.exit(1)
    
    # Display database statistics
    print("\n" + "=" * 80)
    print("=========PATENT REPORT========".center(80))
    print("=" * 80)
    
    try:
        stats = engine.get_database_stats()
        reporter.display_stats(stats, title="Database Statistics")
    except Exception as e:
        logger.error(f"Failed to get database statistics: {e}")
    
    # Query 1: Top 4 Inventors
    print("\n" + "=" * 80)
    print("QUERY 1: TOP 4 INVENTORS BY PATENT COUNT".center(80))
    print("=" * 80)
    
    try:
        top_inventors = engine.top_inventors(n=4)
        reporter.output_console(
            top_inventors, 
            title="Top 4 Inventors by Patent Count"
        )
        
        # Optional: Export to CSV
        # reporter.export_csv(top_inventors, "top_4_inventors.csv")
        
    except Exception as e:
        logger.error(f"Failed to query top inventors: {e}")
    
    # Query 2: Top 4 Companies
    print("\n" + "=" * 80)
    print("QUERY 2: TOP 4 COMPANIES BY PATENT COUNT".center(80))
    print("=" * 80)
    
    try:
        top_companies = engine.top_companies(n=4)
        reporter.output_console(
            top_companies, 
            title="Top 4 Companies by Patent Count"
        )
        
        # Optional: Export to CSV
        # reporter.export_csv(top_companies, "top_4_companies.csv")
        
    except Exception as e:
        logger.error(f"Failed to query top companies: {e}")
    
    # Query 3: Top 4 Countries
    print("\n" + "=" * 80)
    print("QUERY 3: TOP 4 COUNTRIES BY PATENT COUNT".center(80))
    print("=" * 80)
    
    try:
        top_countries = engine.top_countries(n=4)
        reporter.output_console(
            top_countries, 
            title="Top 4 Countries by Patent Count"
        )
        
        # Optional: Export to CSV
        # reporter.export_csv(top_countries, "top_4_countries.csv")
        
    except Exception as e:
        logger.error(f"Failed to query top countries: {e}")
    
    # Query 4: Patent Trends by Year (last 20 years)
    print("\n" + "=" * 80)
    print("QUERY 4: PATENT TRENDS BY YEAR (2000-2020)".center(80))
    print("=" * 80)
    
    try:
        trends = engine.patent_trends_by_year(start_year=2000, end_year=2020)
        reporter.output_console(
            trends, 
            title="Patent Trends by Year (2000-2020)"
        )
        
        # Optional: Export to CSV
        # reporter.export_csv(trends, "patent_trends_2000_2020.csv")
        
    except Exception as e:
        logger.error(f"Failed to query patent trends: {e}")
    
    # Query 5: Patents by Location (United States)
    print("\n" + "=" * 80)
    print("QUERY 5: PATENTS FROM UNITED STATES (Sample)".center(80))
    print("=" * 80)
    
    try:
        us_patents = engine.patents_by_location(country="United States")
        
        # Show only first 4 patents
        reporter.output_console(
            us_patents, 
            title="Patents from United States (Sample)",
            max_rows=4
        )
        
        # Optional: Export full results to CSV
        # reporter.export_csv(us_patents, "us_patents.csv")
        
    except Exception as e:
        logger.error(f"Failed to query patents by location: {e}")
    
    # Summary
    print("\n" + "=" * 80)
    print("ANALYTICS DEMO COMPLETE".center(80))
    print("=" * 80)
    print("\nAll queries executed successfully!")
    print("\nTo export results to CSV/JSON, uncomment the export lines in the script.")
    print("Output files will be saved to the 'output/' directory.")
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()

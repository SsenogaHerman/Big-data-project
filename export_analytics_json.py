"""Export analytics results to JSON files.

This script runs various analytics queries and exports the results to JSON files
in the output/ directory for further analysis or visualization.
"""

import logging
from pathlib import Path
import sys
import json

# Import pipeline modules
from pipeline.logger import setup_logging
from pipeline.config import PipelineConfig
from pipeline.analytics import AnalyticsEngine
from pipeline.report import ReportGenerator


def main():
    """Run analytics and export to JSON files."""
    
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
    logger.info("Patent Data Analytics - JSON Export")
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
        logger.info(f"Output directory: {reporter.output_dir.absolute()}")
        
    except Exception as e:
        logger.error(f"Failed to initialize analytics engine: {e}")
        sys.exit(1)
    
    # Track exported files
    exported_files = []
    
    # Export 1: Database Statistics
    print("\n" + "=" * 80)
    print("EXPORTING: Database Statistics")
    print("=" * 80)
    
    try:
        stats = engine.get_database_stats()
        
        # Convert to list of dictionaries for JSON
        stats_list = [{"table": table, "record_count": count} for table, count in stats.items()]
        
        # Save to JSON
        output_path = reporter.output_dir / "database_statistics.json"
        with open(output_path, 'w') as f:
            json.dump(stats_list, f, indent=2)
        
        exported_files.append(output_path)
        print(f"✓ Exported to: {output_path}")
        logger.info(f"Exported database statistics to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to export database statistics: {e}")
    
    # Export 2: Top 4 Inventors
    print("\n" + "=" * 80)
    print("EXPORTING: Top 4 Inventors by Patent Count")
    print("=" * 80)
    
    try:
        top_inventors = engine.top_inventors(n=4)
        output_path = reporter.export_json(top_inventors, "top_4_inventors.json")
        exported_files.append(output_path)
        logger.info(f"Exported top 4 inventors to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to export top inventors: {e}")
    
    # Export 3: Top 4 Companies
    print("\n" + "=" * 80)
    print("EXPORTING: Top 4 Companies by Patent Count")
    print("=" * 80)
    
    try:
        top_companies = engine.top_companies(n=4)
        output_path = reporter.export_json(top_companies, "top_4_companies.json")
        exported_files.append(output_path)
        logger.info(f"Exported top 4 companies to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to export top companies: {e}")
    
    # Export 4: Top 4 Countries
    print("\n" + "=" * 80)
    print("EXPORTING: Top 4 Countries by Patent Count")
    print("=" * 80)
    
    try:
        top_countries = engine.top_countries(n=4)
        output_path = reporter.export_json(top_countries, "top_4_countries.json")
        exported_files.append(output_path)
        logger.info(f"Exported top 4 countries to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to export top countries: {e}")
    
    # Export 5: Patent Trends by Year (2000-2020)
    print("\n" + "=" * 80)
    print("EXPORTING: Patent Trends by Year (2000-2020)")
    print("=" * 80)
    
    try:
        trends = engine.patent_trends_by_year(start_year=2000, end_year=2020)
        output_path = reporter.export_json(trends, "patent_trends_2000_2020.json")
        exported_files.append(output_path)
        logger.info(f"Exported patent trends to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to export patent trends: {e}")
    
    # Summary
    print("\n" + "=" * 80)
    print("JSON EXPORT COMPLETE")
    print("=" * 80)
    print(f"\nSuccessfully exported {len(exported_files)} files:")
    for file_path in exported_files:
        print(f"  ✓ {file_path.name}")
    
    print(f"\nAll files saved to: {reporter.output_dir.absolute()}")
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()

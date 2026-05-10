"""Report generation module for analytics results.

This module provides the ReportGenerator class for formatting and displaying
query results in various formats (console, CSV, JSON).
"""

import logging
from pathlib import Path
from typing import Optional
import pandas as pd


logger = logging.getLogger('patent_pipeline')


class ReportGenerator:
    """Generates formatted reports from query results.
    
    This class provides methods for outputting query results in multiple formats:
    - Console (formatted tables)
    - CSV files
    - JSON files
    
    Attributes:
        output_dir: Directory for output files (CSV, JSON)
        
    Example:
        >>> generator = ReportGenerator(output_dir=Path("output"))
        >>> generator.output_console(df, title="Top 10 Inventors")
    """
    
    def __init__(self, output_dir: Optional[Path] = None):
        """Initialize report generator.
        
        Args:
            output_dir: Optional directory for output files (default: current directory)
        """
        self.output_dir = output_dir or Path(".")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger('patent_pipeline')
    
    def output_console(
        self, 
        df: pd.DataFrame, 
        title: Optional[str] = None,
        max_rows: Optional[int] = None
    ) -> None:
        """Output DataFrame to console as formatted table.
        
        Args:
            df: DataFrame to display
            title: Optional title to display above the table
            max_rows: Optional maximum number of rows to display (default: all)
            
        Example:
            >>> generator = ReportGenerator()
            >>> generator.output_console(df, title="Top 10 Inventors", max_rows=10)
        """
        # Print title if provided
        if title:
            print("\n" + "=" * 80)
            print(title.center(80))
            print("=" * 80)
        
        # Handle empty DataFrame
        if df.empty:
            print("\n[No data to display]")
            return
        
        # Limit rows if specified
        display_df = df.head(max_rows) if max_rows else df
        
        # Format DataFrame for display
        # Set pandas display options for better formatting
        with pd.option_context(
            'display.max_rows', None,
            'display.max_columns', None,
            'display.width', 1000,
            'display.max_colwidth', 50
        ):
            print("\n" + display_df.to_string(index=False))
        
        # Show row count
        total_rows = len(df)
        displayed_rows = len(display_df)
        
        if displayed_rows < total_rows:
            print(f"\n[Showing {displayed_rows} of {total_rows} rows]")
        else:
            print(f"\n[Total: {total_rows} rows]")
        
        print()
        
        self.logger.debug(f"Displayed {displayed_rows} rows to console")
    
    def export_csv(
        self, 
        df: pd.DataFrame, 
        filename: str,
        include_index: bool = False
    ) -> Path:
        """Export DataFrame to CSV file.
        
        Args:
            df: DataFrame to export
            filename: Output filename (without path)
            include_index: Whether to include DataFrame index (default: False)
            
        Returns:
            Path to the created CSV file
            
        Example:
            >>> generator = ReportGenerator(output_dir=Path("output"))
            >>> path = generator.export_csv(df, "top_inventors.csv")
        """
        output_path = self.output_dir / filename
        
        try:
            df.to_csv(output_path, index=include_index, encoding='utf-8')
            self.logger.info(f"Exported {len(df)} rows to CSV: {output_path}")
            print(f"\n✓ Exported to: {output_path}")
            return output_path
        except Exception as e:
            self.logger.error(f"Failed to export CSV: {e}")
            raise
    
    def export_json(
        self, 
        df: pd.DataFrame, 
        filename: str,
        orient: str = 'records',
        indent: int = 2
    ) -> Path:
        """Export DataFrame to JSON file.
        
        Args:
            df: DataFrame to export
            filename: Output filename (without path)
            orient: JSON orientation ('records', 'index', 'columns', etc.)
            indent: JSON indentation level (default: 2)
            
        Returns:
            Path to the created JSON file
            
        Example:
            >>> generator = ReportGenerator(output_dir=Path("output"))
            >>> path = generator.export_json(df, "top_inventors.json")
        """
        output_path = self.output_dir / filename
        
        try:
            df.to_json(output_path, orient=orient, indent=indent)
            self.logger.info(f"Exported {len(df)} rows to JSON: {output_path}")
            print(f"\n✓ Exported to: {output_path}")
            return output_path
        except Exception as e:
            self.logger.error(f"Failed to export JSON: {e}")
            raise
    
    def display_stats(self, stats: dict, title: str = "Database Statistics") -> None:
        """Display statistics dictionary in formatted table.
        
        Args:
            stats: Dictionary of statistics (key: value pairs)
            title: Title to display above the stats
            
        Example:
            >>> generator = ReportGenerator()
            >>> stats = {'patents': 1000, 'inventors': 500}
            >>> generator.display_stats(stats, title="Database Statistics")
        """
        print("\n" + "=" * 80)
        print(title.center(80))
        print("=" * 80)
        
        # Find longest key for alignment
        max_key_len = max(len(str(k)) for k in stats.keys())
        
        # Print each stat
        for key, value in stats.items():
            # Format large numbers with commas
            if isinstance(value, (int, float)):
                formatted_value = f"{value:,}"
            else:
                formatted_value = str(value)
            
            print(f"  {key:<{max_key_len}} : {formatted_value}")
        
        print("=" * 80)
        print()

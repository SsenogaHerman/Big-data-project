"""Export database schema to schema.sql file.

This script extracts the complete database schema (table definitions, indexes,
foreign keys) from the SQLite database and saves it to a schema.sql file.
"""

import sqlite3
from pathlib import Path


def export_schema(db_path: Path, output_path: Path):
    """Export database schema to SQL file.
    
    Args:
        db_path: Path to SQLite database file
        output_path: Path to output schema.sql file
    """
    print("=" * 80)
    print("DATABASE SCHEMA EXPORT")
    print("=" * 80)
    
    # Check if database exists
    if not db_path.exists():
        print(f"\n[ERROR] Database not found: {db_path}")
        return
    
    print(f"\nDatabase: {db_path}")
    print(f"Output: {output_path}")
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get schema for all tables
    cursor.execute("""
        SELECT sql 
        FROM sqlite_master 
        WHERE type IN ('table', 'index', 'trigger', 'view')
          AND name NOT LIKE 'sqlite_%'
        ORDER BY 
            CASE type
                WHEN 'table' THEN 1
                WHEN 'index' THEN 2
                WHEN 'trigger' THEN 3
                WHEN 'view' THEN 4
            END,
            name
    """)
    
    schema_statements = cursor.fetchall()
    
    # Write schema to file
    with open(output_path, 'w', encoding='utf-8') as f:
        # Write header
        f.write("-- Patent Data Pipeline Database Schema\n")
        f.write("-- Generated from: {}\n".format(db_path))
        f.write("-- Date: {}\n".format(Path(__file__).stat().st_mtime))
        f.write("\n")
        f.write("-- This schema includes:\n")
        f.write("--   - 6 tables (patents, inventors, companies, locations, patent_inventors, patent_companies)\n")
        f.write("--   - Foreign key constraints\n")
        f.write("--   - Indexes for performance\n")
        f.write("--   - CHECK constraints for data validation\n")
        f.write("\n")
        f.write("-- Enable foreign key constraints\n")
        f.write("PRAGMA foreign_keys = ON;\n")
        f.write("\n")
        f.write("=" * 80 + "\n")
        f.write("\n")
        
        # Write each schema statement
        for (sql,) in schema_statements:
            if sql:  # Skip None values
                f.write(sql + ";\n\n")
        
        f.write("-- End of schema\n")
    
    # Get statistics
    cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    table_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")
    index_count = cursor.fetchone()[0]
    
    conn.close()
    
    # Print summary
    print("\n" + "-" * 80)
    print("SCHEMA EXPORT SUMMARY")
    print("-" * 80)
    print(f"Tables exported: {table_count}")
    print(f"Indexes exported: {index_count}")
    print(f"Total statements: {len(schema_statements)}")
    print(f"\n✓ Schema exported successfully to: {output_path}")
    print("=" * 80)


def main():
    """Main function."""
    # Paths
    db_path = Path("data/patents_mapped.db")
    output_path = Path("schema.sql")
    
    # Export schema
    export_schema(db_path, output_path)
    
    print("\nYou can now:")
    print("  1. View the schema: type schema.sql")
    print("  2. Use it to recreate the database structure")
    print("  3. Share it with others to understand your database design")


if __name__ == "__main__":
    main()

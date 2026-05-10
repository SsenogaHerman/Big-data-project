"""Demo script for technology analytics queries (Q8 and Q17).

This script demonstrates the new technology intelligence queries:
- Q8: Technology Sector Trends - Which sectors are growing fastest
- Q17: Emerging Technology Detection - Which CPC classes show >20% YoY growth
"""

import sys
from pathlib import Path
from pipeline.analytics import AnalyticsEngine
from pipeline.report import ReportGenerator

# Fix Windows console encoding for emoji/unicode characters
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        # Python < 3.7
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')


def main():
    """Run technology analytics queries and display results."""
    
    # Initialize analytics engine
    db_path = Path("data/patents_mapped.db")
    engine = AnalyticsEngine(db_path)
    report_gen = ReportGenerator()
    
    print("=" * 80)
    print("         TECHNOLOGY INTELLIGENCE ANALYTICS")
    print("=" * 80)
    print()
    
    # Get database stats first
    print("[DATABASE STATISTICS]")
    print("-" * 80)
    stats = engine.get_database_stats()
    for table, count in stats.items():
        print(f"  {table:20s}: {count:>12,}")
    print()
    
    # Q8: Technology Sector Trends
    print("=" * 80)
    print("Q8: TECHNOLOGY SECTOR TRENDS (2010-2023)")
    print("=" * 80)
    print()
    
    try:
        sector_trends = engine.technology_sector_trends(
            start_year=2010,
            end_year=2023,
            top_n_sectors=5  # Top 5 sectors only
        )
        
        if not sector_trends.empty:
            print(f"[FOUND] {len(sector_trends)} sector-year combinations")
            print()
            
            # Show summary by sector
            print("Summary by Sector (Total Patents 2010-2023):")
            print("-" * 80)
            sector_summary = sector_trends.groupby('wipo_sector_title').agg({
                'patent_count': 'sum',
                'yoy_growth_rate': 'mean'
            }).round(2)
            sector_summary.columns = ['Total Patents', 'Avg YoY Growth %']
            sector_summary = sector_summary.sort_values('Total Patents', ascending=False)
            print(sector_summary.to_string())
            print()
            
            # Show recent trends (last 3 years)
            print("Recent Trends (2021-2023):")
            print("-" * 80)
            recent = sector_trends[sector_trends['year'] >= 2021]
            report_gen.output_console(recent, title="Sector Trends 2021-2023")
            print()
            
            # Identify fastest growing sectors
            print("Fastest Growing Sectors (Avg YoY Growth):")
            print("-" * 80)
            growth_leaders = sector_trends[sector_trends['yoy_growth_rate'].notna()].groupby(
                'wipo_sector_title'
            )['yoy_growth_rate'].mean().sort_values(ascending=False)
            for sector, growth in growth_leaders.head(5).items():
                print(f"  {sector:40s}: {growth:>6.2f}%")
            print()
        else:
            print("[WARNING] No sector trend data found. Make sure wipo_technology table is populated.")
            print()
    
    except Exception as e:
        print(f"[ERROR] Error running Q8: {e}")
        print()
    
    # Q17: Emerging Technologies
    print("=" * 80)
    print("Q17: EMERGING TECHNOLOGIES (>20% YoY Growth)")
    print("=" * 80)
    print()
    
    try:
        emerging = engine.emerging_technologies(
            growth_threshold=20.0,
            min_patents=100,
            year=None  # All years
        )
        
        if not emerging.empty:
            print(f"[FOUND] {len(emerging)} emerging technology classes")
            print()
            
            # Show top 20 by growth rate
            print("Top 20 Emerging Technologies (Highest Growth):")
            print("-" * 80)
            top_emerging = emerging.head(20)
            report_gen.output_console(top_emerging, title="Emerging Technologies")
            print()
            
            # Group by CPC section
            print("Emerging Technologies by Sector:")
            print("-" * 80)
            section_names = {
                'A': 'Human Necessities',
                'B': 'Operations & Transport',
                'C': 'Chemistry & Metallurgy',
                'D': 'Textiles & Paper',
                'E': 'Fixed Constructions',
                'F': 'Mechanical Engineering',
                'G': 'Physics',
                'H': 'Electricity',
                'Y': 'General Tagging'
            }
            
            section_counts = emerging.groupby('cpc_section').size().sort_values(ascending=False)
            for section, count in section_counts.items():
                section_name = section_names.get(section, 'Unknown')
                print(f"  {section} - {section_name:30s}: {count:>3} classes")
            print()
            
            # Show recent emerging technologies (last 2 years)
            recent_year = emerging['year'].max()
            recent_emerging = emerging[emerging['year'] >= recent_year - 1]
            
            if not recent_emerging.empty:
                print(f"Most Recent Emerging Technologies ({recent_year-1}-{recent_year}):")
                print("-" * 80)
                report_gen.output_console(
                    recent_emerging.head(10), 
                    title=f"Recent Emerging Tech {recent_year-1}-{recent_year}"
                )
                print()
        else:
            print("[WARNING] No emerging technologies found. Try lowering growth_threshold or min_patents.")
            print()
    
    except Exception as e:
        print(f"[ERROR] Error running Q17: {e}")
        print()
    
    print("=" * 80)
    print("[SUCCESS] Technology Analytics Complete!")
    print("=" * 80)


if __name__ == "__main__":
    main()

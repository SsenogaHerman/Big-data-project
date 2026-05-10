# Patent Intelligence Dashboard

A multi-page Streamlit dashboard for interactive visualization and analysis of USPTO patent data.

## Features

- **Home/Overview**: High-level statistics, patent trends, and top countries
- **Top Contributors**: Rankings of most prolific inventors and companies
- **Geographic Analysis**: World map and country-level patent distribution
- **Technology Sector Trends (Q8)**: WIPO technology sector analysis over time
- **Emerging Technologies (Q17)**: High-growth CPC technology classes

## Installation

### Prerequisites

- Python 3.8 or higher
- Patent database file at `data/patents_mapped.db`

### Install Dependencies

```bash
pip install streamlit plotly pandas
```

Or install from requirements file:

```bash
pip install -r requirements.txt
```

## Running the Dashboard

From the project root directory, run:

```bash
streamlit run dashboard/Home.py
```

The dashboard will open in your default web browser at `http://localhost:8501`.

### ⏱️ Performance Expectations

**First Run:**
- Initial page load: 30-60 seconds (database queries + cache building)
- Each new page visit: 10-30 seconds (first-time query execution)
- Complex queries (Q8, Q17): May take longer due to window functions

**Subsequent Runs (within 1 hour):**
- Page loads: < 2 seconds (cached data)
- Filter changes: < 2 seconds (cached or quick re-query)
- Navigation: Instant (cached pages)

**Tips for Faster Loading:**
- Start with the Home page (loads basic stats first)
- Let the cache build on first visit
- Avoid changing filters too quickly on first load
- The dashboard gets faster after the initial cache is built

## Configuration

### Database Path

Edit `dashboard/config.py` to change the database path:

```python
DB_PATH = Path("data/patents_mapped.db")
```

### Cache TTL

Data is cached for 1 hour by default. To change the cache duration, edit the `ttl` parameter in `dashboard/utils/data_loader.py`:

```python
@st.cache_data(ttl=3600)  # 3600 seconds = 1 hour
```

### Color Schemes

Customize chart colors in `dashboard/config.py`:

```python
COLORS = {
    'primary': '#1f77b4',
    'secondary': '#ff7f0e',
    # ...
}
```

## Page Descriptions

### 1. Home/Overview

Landing page showing:
- 4 KPI cards (Total Patents, Inventors, Companies, Locations)
- Patent filing trends over time (line chart)
- Top 10 countries by patent count (bar chart)
- Database statistics table

**Filters:**
- Year range slider (2000-2023)

### 2. Top Contributors

Rankings of inventors and companies:
- Sortable tables of top N contributors
- Bar charts comparing top 10 inventors and companies

**Filters:**
- N slider (10, 20, 50, 100)

### 3. Geographic Analysis

Patent distribution across countries:
- Choropleth world map
- Top 15 countries bar chart
- Country details table

**Filters:**
- Country selection dropdown

### 4. Technology Sector Trends (Q8)

WIPO technology sector analysis:
- Multi-line chart showing patent counts by sector over time
- Year-over-year growth rates bar chart
- Detailed data table

**Filters:**
- Year range slider
- Top N sectors slider (3, 5, 10, 15)
- Sector multi-select

### 5. Emerging Technologies (Q17)

High-growth CPC technology classes:
- Top 20 emerging tech table with color-coded growth rates
- CPC section distribution pie chart
- Growth rate histogram

**Filters:**
- Growth threshold slider (10%, 20%, 50%, 100%)
- Minimum patents slider (50, 100, 200, 500)
- Year selection
- CPC section multi-select

## Data Sources

- **Database**: USPTO PatentsView data
- **Tables**: 8 tables with ~42.7M records
  - Entity tables: patents, inventors, companies, locations
  - Junction tables: patent_inventors, patent_companies
  - Classification tables: classifications, wipo_technology

## Technology Stack

- **Framework**: Streamlit 1.28+
- **Visualization**: Plotly Express & Plotly Graph Objects
- **Data Processing**: Pandas
- **Database**: SQLite 3
- **Python**: 3.8+

## Performance

- **Caching**: All queries cached for 1 hour using Streamlit's caching mechanisms
- **Singleton**: AnalyticsEngine instance shared across all sessions
- **Lazy Loading**: Data loaded only when pages are accessed
- **Responsive**: Charts adapt to browser window width

## Error Handling

The dashboard includes comprehensive error handling:
- Database connection errors with clear messages
- Empty result set warnings with filter adjustment suggestions
- Query execution error messages with logging
- Loading spinners during data fetch operations

## Troubleshooting

### Database Not Found

If you see "Database Error: Database not found", ensure:
1. The database file exists at the configured path
2. The path in `dashboard/config.py` is correct
3. You're running the dashboard from the project root directory

### No Data Available

If visualizations show "No data available":
1. Check that the database contains data for the selected filters
2. Try adjusting year ranges or other filters
3. Verify the database tables are populated

### Import Errors

If you see import errors:
1. Ensure all dependencies are installed: `pip install streamlit plotly pandas`
2. Verify you're running from the project root directory
3. Check that the `pipeline` module is accessible

## Development

### Project Structure

```
dashboard/
├── Home.py                          # Entry point, Page 1
├── pages/
│   ├── 1_👥_Top_Contributors.py     # Page 2
│   ├── 2_🌍_Geographic_Analysis.py  # Page 3
│   ├── 3_🔬_Technology_Trends.py    # Page 4
│   └── 4_🚀_Emerging_Tech.py        # Page 5
├── utils/
│   ├── __init__.py
│   ├── data_loader.py               # Cached query wrappers
│   ├── charts.py                    # Plotly chart factories
│   └── styling.py                   # Custom CSS
├── config.py                        # Configuration
└── README.md                        # This file
```

### Adding New Pages

1. Create a new file in `dashboard/pages/` with format: `N_emoji_PageName.py`
2. Import utilities from `dashboard.utils`
3. Follow the existing page structure (title, sidebar, visualizations, footer)
4. Use cached data loader functions from `utils/data_loader.py`

### Adding New Visualizations

1. Add chart factory function to `utils/charts.py`
2. Use Plotly Express or Graph Objects
3. Apply consistent styling (transparent backgrounds, hover modes)
4. Return `go.Figure` object

## License

This dashboard is part of the Patent Data Pipeline project.

## Support

For issues or questions, please refer to the project documentation or contact the development team.

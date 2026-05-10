# Patent Data Pipeline

A Python-based ETL (Extract, Transform, Load) system for processing large-scale USPTO patent datasets from external storage into a structured SQLite database.

## Features

- **Memory Efficient**: Chunk-based processing for handling multi-gigabyte files
- **Data Quality**: Comprehensive validation and cleaning
- **Scalable**: Sequential file processing with batch operations
- **Flexible**: Configurable parameters and multiple output formats
- **Observable**: Comprehensive logging and error handling

## Project Structure

```
patent-data-pipeline/
├── pipeline_src/          # Main pipeline package
│   └── __init__.py
├── config/                # Configuration files
│   └── pipeline_config.yaml
├── logs/                  # Log files (generated)
├── output/                # Query results and reports (generated)
├── data/                  # SQLite database (generated)
├── tests/                 # Test suite
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   ├── property/         # Property-based tests
│   ├── fixtures/         # Test data
│   └── conftest.py       # Pytest configuration
├── requirements.txt       # Python dependencies
├── pytest.ini            # Pytest configuration
├── .gitignore            # Git ignore patterns
└── README.md             # This file
```

## Installation

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

Edit `config/pipeline_config.yaml` to configure:
- External HDD path for source data
- Chunk size for memory management
- Database path and batch size
- Data cleaning rules
- Logging settings
- Output formats

## Usage

(Pipeline execution scripts will be added in subsequent tasks)

## Testing

Run all tests:
```bash
pytest
```

Run specific test types:
```bash
pytest tests/unit/          # Unit tests only
pytest tests/property/      # Property-based tests only
pytest tests/integration/   # Integration tests only
```

Run with coverage:
```bash
pytest --cov=pipeline_src --cov-report=html
```

## Requirements

- Python 3.8+
- pandas >= 2.0.0
- pyyaml >= 6.0
- hypothesis >= 6.0.0
- pytest >= 7.0.0
- psutil >= 5.9.0

## Screenshots

### Interactive Dashboard

The project includes a multi-page Streamlit dashboard for interactive visualization and analysis of patent data.

#### Home/Overview Page
![Dashboard Home](dashboard_UI_screenshots/dashboard1.png)
*Main dashboard showing KPI cards, patent trends, and top countries*

#### Top Contributors
![Top Contributors](dashboard_UI_screenshots/dashboard2.png)
*Rankings of most prolific inventors and companies*

#### Geographic Analysis
![Geographic Analysis](dashboard_UI_screenshots/dashboard3.png)
*World map visualization and country-level patent distribution*

#### Technology Sector Trends (Q8)
![Technology Trends 1](dashboard_UI_screenshots/technology_trends1.png)
*WIPO technology sector analysis over time*

![Technology Trends 2](dashboard_UI_screenshots/technology_trends2.png)
*Year-over-year growth rates by sector*

#### Emerging Technologies (Q17)
![Top 20 Emerging Classes](dashboard_UI_screenshots/top_20_emerging_classes.png)
*High-growth CPC technology classes with color-coded growth rates*

![Emerging Tech Distribution](dashboard_UI_screenshots/Emerging_tech_piechart.png)
*CPC section distribution of emerging technologies*

### Analytics Query Results

#### Database Statistics
![Database Stats](screenshots/stats.png)
*Database record counts and statistics*

![Record Counts](screenshots/record_counts.png)
*Detailed record counts by table*

#### Technology Analytics
![Sector Trends](screenshots/sector trends.png)
*Technology sector patent trends over time*

![Sector Growth](screenshots/sector growth.png)
*Year-over-year growth rates by technology sector*

![Fastest Growing Sectors](screenshots/fastest growing sectors.png)
*Fastest growing technology sectors*

![Emerging Tech by Sector](screenshots/emerging tech by sector.png)
*Emerging technologies grouped by CPC section*

#### Query Results
![Query 1](screenshots/q1.png)
*Top inventors by patent count*

![Query 2](screenshots/q2.png)
*Top companies by patent count*

![Query 3](screenshots/q3.png)
*Top countries by patent count*

![Query 4](screenshots/q4.png)
*Patent trends over time*

![Query 4 Detail](screenshots/q4_1.png)
*Detailed patent filing trends*

## License

(To be determined)

## Authors

Patent Data Pipeline Team

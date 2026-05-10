# Patent Data Pipeline - System Documentation

## Overview

The Patent Data Pipeline is a comprehensive data processing system designed to handle large-scale USPTO (United States Patent and Trademark Office) patent datasets. The system processes approximately 13.5GB of patent data from external storage, cleans and validates the data, stores it in a structured SQLite database, and provides analytics capabilities for insights extraction.

---

## System Architecture

The pipeline follows a modular architecture with six core components:

1. **Configuration Module** - Manages system settings and parameters
2. **File Transfer Module** - Handles data extraction from external storage
3. **Data Cleaning Module** - Validates and transforms raw data
4. **Database Module** - Manages database schema and data insertion
5. **Analytics Module** - Executes SQL queries for insights
6. **Report Module** - Formats and exports results

---

## How the Pipeline Works

### Phase 1: Initialization

**Step 1: Configuration Loading**
- The system loads configuration parameters from `PipelineConfig`
- Key settings include:
  - Chunk size: 5,000 rows (for memory-efficient processing)
  - Batch size: 2,000 rows (for database insertion)
  - Database path: `data/patents_mapped.db`
  - Memory thresholds: 95% warning, 98% critical

**Step 2: Database Schema Creation**
- Creates 8 tables with proper relationships:
  - `locations` - Geographic information
  - `patents` - Patent records
  - `inventors` - Inventor information
  - `companies` - Company/assignee information
  - `patent_inventors` - Patent-inventor relationships (junction table)
  - `patent_companies` - Patent-company relationships (junction table)
  - `classifications` - CPC technology codes (classification table)
  - `wipo_technology` - WIPO technology sectors (classification table)
- Establishes foreign key constraints for referential integrity
- Creates 20+ indexes for query performance

---

### Phase 2: Data Processing

The pipeline processes each TSV file through a standardized workflow:

#### **Step 1: File Type Detection**

The system automatically detects the file type based on filename:
- `g_location_disambiguated.tsv` → locations table
- `g_patent.tsv` → patents table
- `g_inventor_disambiguated.tsv` → inventors table
- `g_assignee_disambiguated.tsv` → companies table
- `g_patent_inventors.tsv` → patent_inventors junction table
- `g_patent_companies.tsv` → patent_companies junction table
- `g_cpc_current.tsv` → classifications table
- `g_wipo_technology.tsv` → wipo_technology table

#### **Step 2: Chunk-Based Extraction**

**Why Chunk-Based Processing?**
- Patent files are very large (multi-GB)
- Loading entire files would exceed available RAM
- Chunk-based processing allows handling unlimited file sizes

**How It Works:**
```
1. Open TSV file
2. Read 5,000 rows into memory (one chunk)
3. Process the chunk
4. Release memory
5. Repeat until file is complete
```

**Benefits:**
- Memory usage stays constant regardless of file size
- System can process 13.5GB of data with limited RAM
- Failed chunks don't affect other chunks

#### **Step 3: Column Mapping**

**Problem:** Each USPTO file has different column names
**Solution:** Automatic column mapping system

**Example Mappings:**

**For `g_assignee_disambiguated.tsv` (Companies):**
```
TSV Column Name                          → Database Column
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
assignee_id                              → company_id
disambig_assignee_organization           → name
disambig_assignee_individual_name_first  → (combined into name)
disambig_assignee_individual_name_last   → (combined into name)
location_id                              → location_id
```

**For `g_inventor_disambiguated.tsv` (Inventors):**
```
TSV Column Name                          → Database Column
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
inventor_id                              → inventor_id
disambig_inventor_name_first             → (combined into name)
disambig_inventor_name_last              → (combined into name)
location_id                              → location_id
```

**Special Handling:**
- **Name Combination:** First and last names are combined into a single `name` field
- **NULL Name Handling:** Empty names are replaced with "Unknown Company" or "Unknown Inventor"
- **Column Filtering:** Only columns that exist in the database schema are kept

#### **Step 4: Data Cleaning**

Each chunk goes through comprehensive cleaning:

**4.1 Deduplication**
- Removes duplicate records based on primary key (e.g., `company_id`, `inventor_id`)
- Uses pandas `drop_duplicates()` keeping first occurrence
- Example: If same company appears 10 times, only 1 is kept

**4.2 Missing Value Handling**
- Strategy: "keep" (preserves NULL values for optional fields)
- Required fields (like `name`) must have values
- NULL values in optional fields (like `location_id`) are preserved

**4.3 Text Normalization**
- Trims leading/trailing whitespace
- Standardizes text format
- Example: "  Apple Inc.  " → "Apple Inc."

**4.4 Date Conversion**
- Converts dates to ISO 8601 format (YYYY-MM-DD)
- Example: "01/15/2024" → "2024-01-15"

**4.5 Coordinate Validation**
- Validates latitude: -90 to 90
- Validates longitude: -180 to 180
- Logs errors for invalid coordinates

#### **Step 5: Database Insertion**

**Batch Insertion Process:**
```
1. Take cleaned chunk (e.g., 3,000 rows after cleaning)
2. Split into batches of 2,000 rows
3. For each batch:
   a. Execute INSERT OR IGNORE query
   b. Commit transaction
   c. Count rows inserted
   d. Log results
4. Continue with next batch
```

**INSERT OR IGNORE Logic:**
- Attempts to insert each row
- If primary key already exists, silently skips (no error)
- If foreign key constraint fails, silently skips
- Only inserts rows that pass all constraints

**Why This Approach?**
- **Idempotent:** Can re-run pipeline without creating duplicates
- **Resilient:** Failed rows don't stop the entire batch
- **Safe:** Maintains referential integrity

---

## File-Specific Processing

### 1. Locations File (`g_location_disambiguated.tsv`)

**Processing Order:** First (referenced by other tables)

**Columns Processed:**
- `location_id` (PRIMARY KEY)
- `city`, `state`, `country`
- `latitude`, `longitude` (with validation)
- `county`, `state_fips`, `county_fips`

**Special Handling:**
- Coordinate validation (lat: -90 to 90, lon: -180 to 180)
- NULL values allowed for all fields except `location_id`

**Result:** 100,452 unique locations

---

### 2. Patents File (`g_patent.tsv`)

**Processing Order:** Second (referenced by junction tables)

**Columns Processed:**
- `patent_id` (PRIMARY KEY)
- `title`, `abstract`
- `filing_date`, `grant_date` (converted to ISO 8601)
- `patent_type`, `num_claims`

**Special Handling:**
- Date conversion to YYYY-MM-DD format
- NULL values allowed for optional fields

**Result:** 9,454,161 patents

---

### 3. Inventors File (`g_inventor_disambiguated.tsv`)

**Processing Order:** Third (references locations)

**Columns Processed:**
- `inventor_id` (PRIMARY KEY)
- `disambig_inventor_name_first` + `disambig_inventor_name_last` → `name`
- `location_id` (FOREIGN KEY to locations)

**Special Handling:**
- **Name Combination:** First and last names combined with space
  - Example: "John" + "Smith" → "John Smith"
- **Empty Name Handling:** If both names are NULL/empty → "Unknown Inventor"
- **Foreign Key:** Only inventors with valid `location_id` are inserted

**Result:** 4,294,034 inventors

---

### 4. Companies File (`g_assignee_disambiguated.tsv`)

**Processing Order:** Fourth (references locations)

**Columns Processed:**
- `assignee_id` → `company_id` (PRIMARY KEY)
- `disambig_assignee_organization` → `name`
- OR `disambig_assignee_individual_name_first` + `disambig_assignee_individual_name_last` → `name`
- `location_id` (FOREIGN KEY to locations)

**Special Handling:**
- **Organization vs Individual:**
  - If `disambig_assignee_organization` exists → use as `name`
  - Otherwise, combine first + last names
- **Empty Name Handling:** If all name fields are NULL/empty → "Unknown Company"
- **Critical Fix:** This prevents 56,463 companies from being dropped due to NULL names

**Result:** 572,495 companies

---

### 5. Patent-Inventors Junction Table (`g_patent_inventors.tsv`)

**Processing Order:** Fifth (references patents and inventors)

**Columns Processed:**
- `patent_id` (FOREIGN KEY to patents)
- `inventor_id` (FOREIGN KEY to inventors)
- PRIMARY KEY: (`patent_id`, `inventor_id`)

**Special Handling:**
- **Simplified Processing:** No data cleaning, just deduplication
- **Foreign Key Enforcement:** Only inserts if both patent and inventor exist
- **Many-to-Many Relationship:** One patent can have multiple inventors, one inventor can have multiple patents

**Result:** 24,035,239 relationships

---

### 6. Patent-Companies Junction Table (`g_patent_companies.tsv`)

**Processing Order:** Sixth (references patents and companies)

**Columns Processed:**
- `patent_id` (FOREIGN KEY to patents)
- `assignee_id` → `company_id` (FOREIGN KEY to companies)
- PRIMARY KEY: (`patent_id`, `company_id`)

**Special Handling:**
- **Simplified Processing:** No data cleaning, just deduplication
- **Foreign Key Enforcement:** Only inserts if both patent and company exist
- **Many-to-Many Relationship:** One patent can have multiple companies, one company can have multiple patents

**Result:** 8,748,737 relationships

---

### 7. Classifications Table (`g_cpc_current.tsv`)

**Processing Order:** Seventh (references patents)

**Columns Processed:**
- `patent_id` (FOREIGN KEY to patents)
- `cpc_section` (A-H, Y)
- `cpc_class` (e.g., H01)
- `cpc_subclass` (e.g., H01L)
- `cpc_subgroup` → `cpc_group` (e.g., H01L21/00)
- `cpc_type` (inventional/additional)

**Special Handling:**
- **Multiple Classifications:** One patent typically has 3-10 CPC codes
- **Hierarchical Structure:** Section → Class → Subclass → Group
- **Deduplication:** Removes exact duplicate rows (all columns must match)
- **Foreign Key Enforcement:** Only inserts if patent exists

**CPC Sections:**
- **A** - Human Necessities
- **B** - Operations & Transport
- **C** - Chemistry & Metallurgy
- **D** - Textiles & Paper
- **E** - Fixed Constructions
- **F** - Mechanical Engineering
- **G** - Physics
- **H** - Electricity
- **Y** - General Tagging

**Result:** ~30-50 million classifications (avg 3-5 per patent)

---

### 8. WIPO Technology Table (`g_wipo_technology.tsv`)

**Processing Order:** Eighth (references patents)

**Columns Processed:**
- `patent_id` (FOREIGN KEY to patents)
- `field_id` → `wipo_field_id` (1-35)
- `sector_title` → `wipo_sector_title` (5 main sectors)
- `field_title` → `wipo_field_title` (35 fields)

**Special Handling:**
- **Multiple Fields:** One patent typically has 1-3 WIPO fields
- **Deduplication:** Based on `patent_id` + `wipo_field_id` combination
- **Foreign Key Enforcement:** Only inserts if patent exists

**WIPO Sectors (5 main categories):**
1. **Electrical Engineering** - Electronics, semiconductors, digital communication
2. **Instruments** - Measurement, medical technology, optics
3. **Chemistry** - Pharmaceuticals, biotechnology, materials
4. **Mechanical Engineering** - Engines, machines, transport
5. **Other Fields** - Furniture, games, civil engineering

**Result:** ~8-10 million technology classifications (avg 1 per patent)

---

## Database Processing Details

### Foreign Key Constraints

**Purpose:** Maintain referential integrity

**How It Works:**
```sql
-- Example: Companies table references locations
CREATE TABLE companies (
    company_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    location_id TEXT,
    FOREIGN KEY (location_id) REFERENCES locations(location_id)
);
```

**Effect:**
- Cannot insert a company with `location_id = 'xyz'` if 'xyz' doesn't exist in locations table
- `INSERT OR IGNORE` silently skips such rows
- Ensures data consistency

**Enabled By:**
```sql
PRAGMA foreign_keys = ON;
```

### Indexes for Performance

**20+ Indexes Created:**

**Primary Key Indexes (automatic):**
- `patents(patent_id)`
- `inventors(inventor_id)`
- `companies(company_id)`
- `locations(location_id)`
- `patent_inventors(patent_id, inventor_id)`
- `patent_companies(patent_id, company_id)`
- `classifications(id)`
- `wipo_technology(id)`

**Foreign Key Indexes:**
- `idx_inventors_location` on `inventors(location_id)`
- `idx_companies_location` on `companies(location_id)`
- `idx_patent_inventors_patent` on `patent_inventors(patent_id)`
- `idx_patent_inventors_inventor` on `patent_inventors(inventor_id)`
- `idx_patent_companies_patent` on `patent_companies(patent_id)`
- `idx_patent_companies_company` on `patent_companies(company_id)`
- `idx_classifications_patent` on `classifications(patent_id)`
- `idx_wipo_patent` on `wipo_technology(patent_id)`

**Query Optimization Indexes:**
- `idx_patents_filing_date` on `patents(filing_date)`
- `idx_patents_grant_date` on `patents(grant_date)`
- `idx_patents_type` on `patents(patent_type)`
- `idx_inventors_name` on `inventors(name)`
- `idx_companies_name` on `companies(name)`
- `idx_locations_country` on `locations(country)`
- `idx_locations_state` on `locations(state)`
- `idx_locations_county` on `locations(county)`
- `idx_classifications_section` on `classifications(cpc_section)`
- `idx_classifications_class` on `classifications(cpc_class)`
- `idx_wipo_sector` on `wipo_technology(wipo_sector_title)`
- `idx_wipo_field` on `wipo_technology(wipo_field_title)`

**Benefits:**
- Speeds up JOIN operations (10-100x faster)
- Speeds up WHERE clause filtering
- Speeds up ORDER BY sorting
- Essential for queries on 85-100+ million records

### Transaction Management

**Batch Commits:**
```python
for batch in chunks:
    # Insert batch
    cursor.executemany(query, batch)
    # Commit after each batch
    conn.commit()
```

**Benefits:**
- If system crashes, only current batch is lost
- Other batches are already committed
- Can resume processing from last successful batch

### Memory Management

**Monitoring:**
- Checks memory usage after each chunk
- Warns at 95% usage
- Triggers garbage collection at 98% usage

**Cleanup:**
- Releases DataFrame memory after each chunk
- Clears batch data after insertion
- Closes database connections properly

---

## Data Quality Measures

### 1. Deduplication
- **Method:** Remove duplicates based on primary key
- **Example:** 8,751,310 rows → 572,495 unique companies (93.5% duplicates removed)
- **Why:** Same company appears multiple times in source data

### 2. NULL Handling
- **Required Fields:** Must have values (e.g., `name`)
- **Optional Fields:** NULL allowed (e.g., `location_id`)
- **Placeholder Values:** "Unknown Company" for missing names

### 3. Data Validation
- **Type Checking:** Ensures correct data types (TEXT, INTEGER, REAL, DATE)
- **Constraint Checking:** Validates CHECK constraints (coordinate ranges)
- **Foreign Key Checking:** Ensures referenced records exist

### 4. Error Logging
- All validation errors logged with row details
- Failed insertions logged but don't stop processing
- Summary statistics provided at end

---

## Performance Characteristics

### Processing Speed
- **Chunk Processing:** ~5,000 rows per second
- **Database Insertion:** ~2,000 rows per second
- **Total Time:** ~20-30 minutes for complete dataset

### Memory Usage
- **Peak Memory:** ~500MB (with 5,000 row chunks)
- **Constant Memory:** Doesn't increase with file size
- **Scalability:** Can handle unlimited file sizes

### Database Size
- **Final Database:** ~20GB (compressed from 13.5GB+ TSV)
- **With Indexes:** ~25-30GB total
- **Query Performance:** Sub-second for most queries

---

## Analytics Capabilities

### Available Queries

**1. Top N Rankings**
- Top inventors by patent count
- Top companies by patent count
- Top countries by patent count

**2. Time-Series Analysis**
- Patent trends by year
- Growth rate analysis
- Trend forecasting

**3. Geographic Analysis**
- Patents by country/state/county
- Geographic distribution
- Innovation hotspots

**4. Relationship Analysis**
- Inventor-patent relationships
- Company-patent relationships
- Collaboration networks

**5. Technology Sector Trends (Q8)**
- WIPO technology sector analysis over time
- Year-over-year growth rates by sector
- Fastest growing technology sectors
- Sector-specific patent counts and trends

**6. Emerging Technologies (Q17)**
- High-growth CPC technology classes
- Detection of emerging tech with >20% YoY growth
- CPC section distribution analysis
- Technology class growth rate tracking

### Output Formats

**1. Console Output**
- Formatted tables
- Row counts
- Summary statistics

**2. CSV Export**
- Standard CSV format
- Column headers included
- Excel-compatible

**3. JSON Export**
- Array of objects format
- Proper NULL handling
- Web-compatible

---

## Interactive Dashboard

### Streamlit Dashboard

A multi-page interactive web dashboard provides visual analytics and exploration of the patent data.

**Location:** `dashboard/` directory

**Pages:**
1. **Home/Overview** - KPI cards, patent trends, top countries
2. **Top Contributors** - Inventor and company rankings with dynamic filtering
3. **Geographic Analysis** - World map visualization and country details
4. **Technology Sector Trends (Q8)** - WIPO sector analysis with time-series charts
5. **Emerging Technologies (Q17)** - High-growth CPC classes with growth rate visualization

**Features:**
- **Interactive Filters:** Year ranges, top N selections, sector/technology filters
- **Caching:** 1-hour data caching for fast performance
- **Responsive Charts:** Plotly visualizations that adapt to screen size
- **Real-time Updates:** Filter changes update visualizations instantly
- **Export Capabilities:** Download data as CSV from tables

**Running the Dashboard:**
```bash
streamlit run dashboard/Home.py
```

**Performance:**
- First load: 30-60 seconds (database queries + cache building)
- Subsequent loads: <2 seconds (cached data)
- Cache duration: 1 hour

**Technology Stack:**
- Streamlit 1.28+ for web framework
- Plotly for interactive visualizations
- Pandas for data processing
- SQLite for database queries

---

## Error Handling

### File-Level Errors
- **File Not Found:** Logs error, continues with next file
- **Invalid Format:** Logs error, skips file
- **Read Errors:** Logs error, continues with next chunk

### Data-Level Errors
- **Validation Errors:** Logs error, skips row
- **Foreign Key Violations:** Silently skips (INSERT OR IGNORE)
- **Duplicate Keys:** Silently skips (INSERT OR IGNORE)

### System-Level Errors
- **Memory Overflow:** Triggers garbage collection
- **Database Lock:** Retries with timeout (30 seconds)
- **Connection Loss:** Retries up to 3 times

---

## Key Design Decisions

### 1. Chunk-Based Processing
**Decision:** Process files in 5,000-row chunks
**Reason:** Enables processing of unlimited file sizes with limited RAM
**Trade-off:** Slightly slower than loading entire file, but much more reliable

### 2. INSERT OR IGNORE
**Decision:** Use INSERT OR IGNORE instead of checking for existence
**Reason:** Simpler code, idempotent operations, handles duplicates automatically
**Trade-off:** Can't distinguish between duplicates and constraint violations

### 3. Placeholder Names
**Decision:** Use "Unknown Company" for missing names
**Reason:** Preserves all records, maintains referential integrity
**Trade-off:** Some records have generic names

### 4. Sequential Processing
**Decision:** Process files one at a time
**Reason:** Simpler code, easier to debug, sufficient performance
**Trade-off:** Could be faster with parallel processing

### 5. SQLite Database
**Decision:** Use SQLite instead of PostgreSQL/MySQL
**Reason:** No server setup, portable, sufficient for 40M records
**Trade-off:** Limited concurrent write access

---

## Summary Statistics

### Final Database Contents
- **Patents:** 9,454,161 records
- **Inventors:** 4,294,034 records
- **Companies:** 572,495 records
- **Locations:** 100,452 records
- **Patent-Inventor Relationships:** 24,035,239 records
- **Patent-Company Relationships:** 8,748,737 records
- **CPC Classifications:** ~30-50 million records
- **WIPO Technology Fields:** ~8-10 million records
- **Total Records:** ~85-100 million records

### Processing Statistics
- **Source Data Size:** 13.5GB+ (TSV files)
- **Database Size:** 25-30GB (with indexes)
- **Processing Time:** ~30 minutes (core tables) + 1-2 hours (classification tables)
- **Memory Usage:** ~500MB peak
- **Success Rate:** 99.9% (after deduplication)

---

## Conclusion

The Patent Data Pipeline successfully processes large-scale USPTO patent data through a robust, memory-efficient architecture. The system handles 13.5GB+ of source data, performs comprehensive data cleaning and validation, maintains referential integrity through foreign key constraints, and provides powerful analytics capabilities including technology sector trends and emerging technology detection. The modular design allows for easy maintenance and extension, while the chunk-based processing ensures scalability to even larger datasets. The integrated Streamlit dashboard provides an intuitive interface for exploring and visualizing patent intelligence insights.

-- Patent Data Pipeline Database Schema
-- Generated from: data\patents_mapped.db
-- Date: 1777899223.5471718

-- This schema includes:
--   - 6 tables (patents, inventors, companies, locations, patent_inventors, patent_companies)
--   - Foreign key constraints
--   - Indexes for performance
--   - CHECK constraints for data validation

-- Enable foreign key constraints
PRAGMA foreign_keys = ON;

================================================================================

CREATE TABLE classifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patent_id TEXT NOT NULL,
                    cpc_section TEXT,
                    cpc_class TEXT,
                    cpc_subclass TEXT,
                    cpc_group TEXT,
                    cpc_type TEXT,
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
                );

CREATE TABLE companies (
                    company_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    location_id TEXT,
                    FOREIGN KEY (location_id) REFERENCES locations(location_id)
                );

CREATE TABLE inventors (
                    inventor_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    location_id TEXT,
                    FOREIGN KEY (location_id) REFERENCES locations(location_id)
                );

CREATE TABLE locations (
                    location_id TEXT PRIMARY KEY,
                    city TEXT,
                    state TEXT,
                    country TEXT,
                    latitude REAL CHECK(latitude >= -90 AND latitude <= 90),
                    longitude REAL CHECK(longitude >= -180 AND longitude <= 180),
                    county TEXT,
                    state_fips TEXT,
                    county_fips TEXT
                );

CREATE TABLE patent_companies (
                    patent_id TEXT,
                    company_id TEXT,
                    PRIMARY KEY (patent_id, company_id),
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                    FOREIGN KEY (company_id) REFERENCES companies(company_id)
                );

CREATE TABLE patent_inventors (
                    patent_id TEXT,
                    inventor_id TEXT,
                    PRIMARY KEY (patent_id, inventor_id),
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                    FOREIGN KEY (inventor_id) REFERENCES inventors(inventor_id)
                );

CREATE TABLE patents (
                    patent_id TEXT PRIMARY KEY,
                    title TEXT,
                    abstract TEXT,
                    filing_date DATE,
                    grant_date DATE,
                    patent_type TEXT,
                    num_claims INTEGER
                );

CREATE TABLE wipo_technology (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    patent_id TEXT NOT NULL,
                    wipo_field_id INTEGER,
                    wipo_sector_title TEXT,
                    wipo_field_title TEXT,
                    FOREIGN KEY (patent_id) REFERENCES patents(patent_id)
                );

CREATE INDEX idx_classifications_class ON classifications(cpc_class);

CREATE INDEX idx_classifications_patent ON classifications(patent_id);

CREATE INDEX idx_classifications_section ON classifications(cpc_section);

CREATE INDEX idx_companies_location ON companies(location_id);

CREATE INDEX idx_companies_name ON companies(name);

CREATE INDEX idx_inventors_location ON inventors(location_id);

CREATE INDEX idx_inventors_name ON inventors(name);

CREATE INDEX idx_locations_country ON locations(country);

CREATE INDEX idx_locations_county ON locations(county);

CREATE INDEX idx_locations_state ON locations(state);

CREATE INDEX idx_patent_companies_company ON patent_companies(company_id);

CREATE INDEX idx_patent_companies_patent ON patent_companies(patent_id);

CREATE INDEX idx_patent_inventors_inventor ON patent_inventors(inventor_id);

CREATE INDEX idx_patent_inventors_patent ON patent_inventors(patent_id);

CREATE INDEX idx_patents_filing_date ON patents(filing_date);

CREATE INDEX idx_patents_grant_date ON patents(grant_date);

CREATE INDEX idx_patents_type ON patents(patent_type);

CREATE INDEX idx_wipo_field ON wipo_technology(wipo_field_title);

CREATE INDEX idx_wipo_patent ON wipo_technology(patent_id);

CREATE INDEX idx_wipo_sector ON wipo_technology(wipo_sector_title);

-- End of schema

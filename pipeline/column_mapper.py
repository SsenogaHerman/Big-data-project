"""Column mapping utilities for USPTO patent data files.

This module provides column name mapping to align various USPTO data file
formats with the database schema. Each USPTO file has different column names,
and this mapper ensures they match the expected schema.
"""

import logging
from typing import Dict, List
import pandas as pd


logger = logging.getLogger('patent_pipeline')


# Column mappings for each USPTO file type
COLUMN_MAPPINGS = {
    'g_location_disambiguated': {
        'disambig_city': 'city',
        'disambig_state': 'state',
        'disambig_country': 'country',
        # Keep: location_id, latitude, longitude, county, state_fips, county_fips
    },
    
    'g_patent': {
        'patent_title': 'title',
        'patent_date': 'filing_date',
        # Keep: patent_id, patent_type, num_claims
        # Note: abstract not in this file, grant_date not in this file
    },
    
    'g_patent_abstract': {
        'patent_abstract': 'abstract',
        # Keep: patent_id
    },
    
    'g_inventor_disambiguated': {
        'disambig_inventor_name_first': 'name_first',
        'disambig_inventor_name_last': 'name_last',
        # Keep: inventor_id, location_id
        # Will combine name_first and name_last into 'name' field
    },
    
    'g_assignee_disambiguated': {
        'disambig_assignee_organization': 'name',
        'disambig_assignee_individual_name_first': 'individual_name_first',
        'disambig_assignee_individual_name_last': 'individual_name_last',
        # Keep: assignee_id (maps to company_id), location_id
    },
    
    'g_cpc_current': {
        'cpc_subgroup': 'cpc_group',  # Rename subgroup to group
        # Keep: patent_id, cpc_section, cpc_class, cpc_subclass, cpc_type
    },
    
    'g_wipo_technology': {
        'field_id': 'wipo_field_id',
        'sector_title': 'wipo_sector_title',
        'field_title': 'wipo_field_title',
        # Keep: patent_id
    }
}


# Target table for each file type
FILE_TO_TABLE_MAPPING = {
    'g_location_disambiguated': 'locations',
    'g_patent': 'patents',
    'g_patent_abstract': 'patents',  # Will need to merge with existing patents
    'g_inventor_disambiguated': 'inventors',
    'g_assignee_disambiguated': 'companies',
    'g_patent_inventors': 'patent_inventors',  # Junction table file
    'g_patent_companies': 'patent_companies',  # Junction table file
    'g_cpc_current': 'classifications',  # CPC technology classifications
    'g_wipo_technology': 'wipo_technology',  # WIPO technology sectors
}


def detect_file_type(file_path_or_name: str) -> str:
    """Detect the USPTO file type from the file path or name.
    
    Args:
        file_path_or_name: File path or name (e.g., 'g_patent.tsv' or '/path/to/g_patent.tsv')
    
    Returns:
        File type identifier (e.g., 'g_patent')
    
    Example:
        >>> detect_file_type('data_raw/g_patent/g_patent.tsv')
        'g_patent'
        >>> detect_file_type('g_location_disambiguated.tsv')
        'g_location_disambiguated'
    """
    file_name = file_path_or_name.split('/')[-1].split('\\')[-1]  # Get filename from path
    
    # Remove .tsv extension if present
    if file_name.endswith('.tsv'):
        file_name = file_name[:-4]
    
    # IMPORTANT: Check junction table names FIRST (more specific)
    # before checking main table names (less specific)
    # This prevents 'g_patent_inventors' from matching 'g_patent'
    junction_tables = ['g_patent_inventors', 'g_patent_companies']
    for file_type in junction_tables:
        if file_type in file_name:
            return file_type
    
    # Then check main table file types
    for file_type in COLUMN_MAPPINGS.keys():
        if file_type in file_name:
            return file_type
    
    logger.warning(f"Unknown file type: {file_name}")
    return 'unknown'


def get_target_table(file_type: str) -> str:
    """Get the target database table for a file type.
    
    Args:
        file_type: USPTO file type identifier
    
    Returns:
        Target table name, or None if not mapped
    
    Example:
        >>> get_target_table('g_patent')
        'patents'
        >>> get_target_table('g_location_disambiguated')
        'locations'
    """
    return FILE_TO_TABLE_MAPPING.get(file_type)


def map_columns(df: pd.DataFrame, file_type: str) -> pd.DataFrame:
    """Map DataFrame columns to match database schema.
    
    Renames columns according to the mapping for the specified file type.
    Also performs any necessary data transformations (e.g., combining name fields).
    
    Args:
        df: DataFrame with original column names
        file_type: USPTO file type identifier
    
    Returns:
        DataFrame with renamed columns matching database schema
    
    Example:
        >>> df = pd.DataFrame({'patent_title': ['Title 1'], 'patent_date': ['2024-01-15']})
        >>> mapped_df = map_columns(df, 'g_patent')
        >>> list(mapped_df.columns)
        ['title', 'filing_date']
    """
    if file_type not in COLUMN_MAPPINGS:
        logger.warning(f"No column mapping defined for file type: {file_type}")
        return df
    
    df_mapped = df.copy()
    mapping = COLUMN_MAPPINGS[file_type]
    
    # Apply column renaming
    if mapping:
        df_mapped = df_mapped.rename(columns=mapping)
        logger.debug(f"Applied column mapping for {file_type}: {mapping}")
    
    # Special handling for inventor names (combine first and last)
    if file_type == 'g_inventor_disambiguated':
        if 'name_first' in df_mapped.columns and 'name_last' in df_mapped.columns:
            # Combine first and last name into single 'name' field
            df_mapped['name'] = (
                df_mapped['name_first'].fillna('') + ' ' + 
                df_mapped['name_last'].fillna('')
            ).str.strip()
            # Drop the individual name columns
            df_mapped = df_mapped.drop(columns=['name_first', 'name_last'])
            logger.debug("Combined inventor first and last names into 'name' field")
    
    # Special handling for assignees (companies)
    if file_type == 'g_assignee_disambiguated':
        # Rename assignee_id to company_id
        if 'assignee_id' in df_mapped.columns:
            df_mapped = df_mapped.rename(columns={'assignee_id': 'company_id'})
        
        # Use organization name if available, otherwise combine individual names
        if 'name' in df_mapped.columns:
            # Organization name already mapped
            # Replace NULL/empty names with placeholder
            df_mapped['name'] = df_mapped['name'].fillna('Unknown Company')
            empty_mask = df_mapped['name'].str.strip() == ''
            df_mapped.loc[empty_mask, 'name'] = 'Unknown Company'
            
            empty_count = empty_mask.sum()
            if empty_count > 0:
                logger.debug(f"Replaced {empty_count} empty organization names with 'Unknown Company'")
        elif 'individual_name_first' in df_mapped.columns and 'individual_name_last' in df_mapped.columns:
            df_mapped['name'] = (
                df_mapped['individual_name_first'].fillna('') + ' ' + 
                df_mapped['individual_name_last'].fillna('')
            ).str.strip()
            
            # Replace empty names with placeholder
            empty_mask = df_mapped['name'] == ''
            df_mapped.loc[empty_mask, 'name'] = 'Unknown Company'
            
            empty_count = empty_mask.sum()
            if empty_count > 0:
                logger.debug(f"Replaced {empty_count} empty individual names with 'Unknown Company'")
            
            df_mapped = df_mapped.drop(columns=['individual_name_first', 'individual_name_last'])
            logger.debug("Combined assignee individual names into 'name' field")
    
    return df_mapped


def get_required_columns(table_name: str) -> List[str]:
    """Get the list of required columns for a database table.
    
    Args:
        table_name: Database table name
    
    Returns:
        List of required column names
    
    Example:
        >>> get_required_columns('patents')
        ['patent_id', 'title', 'patent_type', 'num_claims']
    """
    required_columns = {
        'locations': ['location_id'],  # Other columns optional
        'patents': ['patent_id'],  # Other columns optional
        'inventors': ['inventor_id', 'name'],
        'companies': ['company_id', 'name'],
        'patent_inventors': ['patent_id', 'inventor_id'],
        'patent_companies': ['patent_id', 'company_id'],
        'classifications': ['patent_id'],  # Only patent_id is required
        'wipo_technology': ['patent_id'],  # Only patent_id is required
    }
    
    return required_columns.get(table_name, [])


def validate_required_columns(df: pd.DataFrame, table_name: str) -> bool:
    """Validate that DataFrame has all required columns for the target table.
    
    Args:
        df: DataFrame to validate
        table_name: Target database table name
    
    Returns:
        True if all required columns are present, False otherwise
    
    Example:
        >>> df = pd.DataFrame({'patent_id': ['P1'], 'title': ['Title 1']})
        >>> validate_required_columns(df, 'patents')
        True
    """
    required = get_required_columns(table_name)
    missing = [col for col in required if col not in df.columns]
    
    if missing:
        logger.error(
            f"Missing required columns for table '{table_name}': {missing}. "
            f"Available columns: {list(df.columns)}"
        )
        return False
    
    logger.debug(f"All required columns present for table '{table_name}'")
    return True


def select_table_columns(df: pd.DataFrame, table_name: str) -> pd.DataFrame:
    """Select only the columns that exist in the database table schema.
    
    Filters the DataFrame to include only columns that are defined in the
    database schema for the target table. Extra columns are dropped.
    
    Args:
        df: DataFrame with potentially extra columns
        table_name: Target database table name
    
    Returns:
        DataFrame with only schema-defined columns
    
    Example:
        >>> df = pd.DataFrame({'patent_id': ['P1'], 'title': ['T1'], 'extra': ['X']})
        >>> filtered = select_table_columns(df, 'patents')
        >>> 'extra' in filtered.columns
        False
    """
    # Define schema columns for each table
    schema_columns = {
        'locations': [
            'location_id', 'city', 'state', 'country', 
            'latitude', 'longitude', 'county', 'state_fips', 'county_fips'
        ],
        'patents': [
            'patent_id', 'title', 'abstract', 'filing_date', 
            'grant_date', 'patent_type', 'num_claims'
        ],
        'inventors': [
            'inventor_id', 'name', 'location_id'
        ],
        'companies': [
            'company_id', 'name', 'location_id'
        ],
        'patent_inventors': [
            'patent_id', 'inventor_id'
        ],
        'patent_companies': [
            'patent_id', 'company_id'
        ],
        'classifications': [
            'patent_id', 'cpc_section', 'cpc_class', 'cpc_subclass', 'cpc_group', 'cpc_type'
        ],
        'wipo_technology': [
            'patent_id', 'wipo_field_id', 'wipo_sector_title', 'wipo_field_title'
        ],
    }
    
    if table_name not in schema_columns:
        logger.warning(f"Unknown table name: {table_name}")
        return df
    
    # Get columns that exist in both DataFrame and schema
    available_columns = [col for col in schema_columns[table_name] if col in df.columns]
    
    # Log dropped columns
    dropped_columns = [col for col in df.columns if col not in schema_columns[table_name]]
    if dropped_columns:
        logger.debug(f"Dropping extra columns for table '{table_name}': {dropped_columns}")
    
    return df[available_columns]


def is_junction_table_file(file_type: str) -> bool:
    """Check if a file type is for a junction table.
    
    Junction table files contain relationship data (patent_id + inventor_id/company_id)
    and should be processed differently from main entity tables.
    
    Args:
        file_type: USPTO file type identifier
    
    Returns:
        True if file is for a junction table, False otherwise
    
    Example:
        >>> is_junction_table_file('g_patent_inventors')
        True
        >>> is_junction_table_file('g_inventor_disambiguated')
        False
    """
    junction_tables = ['g_patent_inventors', 'g_patent_companies']
    return file_type in junction_tables


def is_classification_file(file_type: str) -> bool:
    """Check if a file type is for a classification table.
    
    Classification files contain technology classification data (CPC codes, WIPO fields)
    and should be processed differently from main entity tables.
    
    Args:
        file_type: USPTO file type identifier
    
    Returns:
        True if file is for a classification table, False otherwise
    
    Example:
        >>> is_classification_file('g_cpc_current')
        True
        >>> is_classification_file('g_wipo_technology')
        True
        >>> is_classification_file('g_patent')
        False
    """
    classification_tables = ['g_cpc_current', 'g_wipo_technology']
    return file_type in classification_tables


def prepare_junction_table_data(
    df: pd.DataFrame,
    file_type: str
) -> pd.DataFrame:
    """Prepare DataFrame for junction table insertion.
    
    Junction tables only need the relationship columns (patent_id + entity_id).
    No cleaning is needed, just deduplication of the relationship pairs.
    
    Args:
        df: Raw DataFrame from TSV file
        file_type: USPTO file type identifier
    
    Returns:
        Prepared DataFrame with only junction table columns
    
    Example:
        >>> df = pd.DataFrame({
        ...     'patent_id': ['P1', 'P1', 'P2'],
        ...     'inventor_id': ['I1', 'I2', 'I1'],
        ...     'extra_col': ['X', 'Y', 'Z']
        ... })
        >>> result = prepare_junction_table_data(df, 'g_patent_inventors')
        >>> list(result.columns)
        ['patent_id', 'inventor_id']
    """
    if file_type == 'g_patent_inventors':
        # Extract only patent_id and inventor_id
        if 'patent_id' not in df.columns or 'inventor_id' not in df.columns:
            logger.error("Missing required columns for patent_inventors table")
            return None
        
        df_junction = df[['patent_id', 'inventor_id']].copy()
        df_junction = df_junction.drop_duplicates()
        
        logger.info(
            f"Prepared {len(df_junction)} unique patent-inventor relationships "
            f"for 'patent_inventors' table"
        )
        return df_junction
    
    elif file_type == 'g_patent_companies':
        # Extract only patent_id and company_id
        # Note: assignee_id should be renamed to company_id
        if 'patent_id' not in df.columns:
            logger.error("Missing patent_id column for patent_companies table")
            return None
        
        # Handle both company_id and assignee_id column names
        if 'company_id' in df.columns:
            entity_col = 'company_id'
        elif 'assignee_id' in df.columns:
            entity_col = 'assignee_id'
            df = df.rename(columns={'assignee_id': 'company_id'})
        else:
            logger.error("Missing company_id or assignee_id column for patent_companies table")
            return None
        
        df_junction = df[['patent_id', 'company_id']].copy()
        df_junction = df_junction.drop_duplicates()
        
        logger.info(
            f"Prepared {len(df_junction)} unique patent-company relationships "
            f"for 'patent_companies' table"
        )
        return df_junction
    
    else:
        logger.warning(f"Unknown junction table file type: {file_type}")
        return None


def prepare_classification_data(
    df: pd.DataFrame,
    file_type: str
) -> pd.DataFrame:
    """Prepare DataFrame for classification table insertion.
    
    Classification tables (CPC and WIPO) can have multiple entries per patent.
    We deduplicate based on ALL columns (patent_id + classification fields).
    
    Args:
        df: Raw DataFrame from TSV file
        file_type: USPTO file type identifier
    
    Returns:
        Prepared DataFrame with deduplicated classification data
    
    Example:
        >>> df = pd.DataFrame({
        ...     'patent_id': ['P1', 'P1', 'P1'],
        ...     'cpc_section': ['H', 'H', 'G'],
        ...     'cpc_class': ['H01', 'H01', 'G06']
        ... })
        >>> result = prepare_classification_data(df, 'g_cpc_current')
        >>> len(result)
        2  # P1 with H01 appears twice, deduplicated to 1
    """
    if file_type == 'g_cpc_current':
        # For CPC classifications, deduplicate on patent_id + all CPC fields
        # A patent can have multiple CPC codes, but not duplicate combinations
        required_cols = ['patent_id']
        if not all(col in df.columns for col in required_cols):
            logger.error("Missing required columns for classifications table")
            return None
        
        # Select relevant columns
        cpc_cols = ['patent_id', 'cpc_section', 'cpc_class', 'cpc_subclass', 
                    'cpc_group', 'cpc_type']
        available_cols = [col for col in cpc_cols if col in df.columns]
        
        df_class = df[available_cols].copy()
        
        # Drop duplicates based on ALL columns (exact duplicate rows)
        initial_count = len(df_class)
        df_class = df_class.drop_duplicates()
        duplicates_removed = initial_count - len(df_class)
        
        logger.info(
            f"Prepared {len(df_class)} unique CPC classifications "
            f"(removed {duplicates_removed} exact duplicates)"
        )
        return df_class
    
    elif file_type == 'g_wipo_technology':
        # For WIPO technology, deduplicate on patent_id + wipo_field_id
        # A patent can have multiple WIPO fields, but not duplicate field assignments
        required_cols = ['patent_id']
        if not all(col in df.columns for col in required_cols):
            logger.error("Missing required columns for wipo_technology table")
            return None
        
        # Select relevant columns
        wipo_cols = ['patent_id', 'wipo_field_id', 'wipo_sector_title', 'wipo_field_title']
        available_cols = [col for col in wipo_cols if col in df.columns]
        
        df_wipo = df[available_cols].copy()
        
        # Drop duplicates based on patent_id + wipo_field_id
        # (same patent shouldn't have same field_id twice)
        initial_count = len(df_wipo)
        if 'wipo_field_id' in df_wipo.columns:
            df_wipo = df_wipo.drop_duplicates(subset=['patent_id', 'wipo_field_id'])
        else:
            # If no field_id, drop exact duplicate rows
            df_wipo = df_wipo.drop_duplicates()
        
        duplicates_removed = initial_count - len(df_wipo)
        
        logger.info(
            f"Prepared {len(df_wipo)} unique WIPO technology assignments "
            f"(removed {duplicates_removed} duplicates)"
        )
        return df_wipo
    
    else:
        logger.warning(f"Unknown classification file type: {file_type}")
        return None


def prepare_dataframe_for_table(
    df: pd.DataFrame, 
    file_path_or_name: str
) -> tuple[pd.DataFrame, str]:
    """Complete preparation of DataFrame for database insertion.
    
    This function handles both main entity tables and junction tables:
    - Main tables: Apply column mapping, cleaning, and validation
    - Junction tables: Extract only relationship columns, deduplicate
    
    Args:
        df: Raw DataFrame from TSV file
        file_path_or_name: File path or name for type detection
    
    Returns:
        Tuple of (prepared DataFrame, target table name)
        Returns (None, None) if preparation fails
    
    Example:
        >>> df = pd.DataFrame({'patent_title': ['Title 1'], 'patent_date': ['2024-01-15']})
        >>> prepared_df, table = prepare_dataframe_for_table(df, 'g_patent.tsv')
        >>> table
        'patents'
        >>> 'title' in prepared_df.columns
        True
    """
    # Detect file type
    file_type = detect_file_type(file_path_or_name)
    logger.info(f"Detected file type: {file_type}")
    
    # Check if this is a junction table file
    if is_junction_table_file(file_type):
        logger.info(f"Processing as junction table file: {file_type}")
        
        # Get target table
        table_name = get_target_table(file_type)
        if table_name is None:
            logger.warning(f"No target table defined for file type: {file_type}")
            return None, None
        
        # Prepare junction table data (no mapping needed, just extract columns)
        df_prepared = prepare_junction_table_data(df, file_type)
        
        if df_prepared is None or df_prepared.empty:
            logger.error(f"Failed to prepare junction table data for: {file_type}")
            return None, None
        
        # Validate required columns
        if not validate_required_columns(df_prepared, table_name):
            logger.error(f"DataFrame validation failed for table: {table_name}")
            return None, None
        
        logger.info(
            f"Successfully prepared DataFrame for junction table '{table_name}': "
            f"{len(df_prepared)} rows, {len(df_prepared.columns)} columns"
        )
        
        return df_prepared, table_name
    
    # Check if this is a classification file
    elif is_classification_file(file_type):
        logger.info(f"Processing as classification file: {file_type}")
        
        # Get target table
        table_name = get_target_table(file_type)
        if table_name is None:
            logger.warning(f"No target table defined for file type: {file_type}")
            return None, None
        
        # Map columns first
        df_mapped = map_columns(df, file_type)
        
        # Prepare classification data (deduplicate appropriately)
        df_prepared = prepare_classification_data(df_mapped, file_type)
        
        if df_prepared is None or df_prepared.empty:
            logger.error(f"Failed to prepare classification data for: {file_type}")
            return None, None
        
        # Select only schema columns
        df_filtered = select_table_columns(df_prepared, table_name)
        
        # Validate required columns
        if not validate_required_columns(df_filtered, table_name):
            logger.error(f"DataFrame validation failed for table: {table_name}")
            return None, None
        
        logger.info(
            f"Successfully prepared DataFrame for classification table '{table_name}': "
            f"{len(df_filtered)} rows, {len(df_filtered.columns)} columns"
        )
        
        return df_filtered, table_name
    
    else:
        # Regular main table processing
        logger.info(f"Processing as main entity table file: {file_type}")
        
        # Get target table
        table_name = get_target_table(file_type)
        if table_name is None:
            logger.warning(f"No target table defined for file type: {file_type}")
            return None, None
        
        # Map columns
        df_mapped = map_columns(df, file_type)
        
        # Select only schema columns
        df_filtered = select_table_columns(df_mapped, table_name)
        
        # Validate required columns
        if not validate_required_columns(df_filtered, table_name):
            logger.error(f"DataFrame validation failed for table: {table_name}")
            return None, None
        
        logger.info(
            f"Successfully prepared DataFrame for table '{table_name}': "
            f"{len(df_filtered)} rows, {len(df_filtered.columns)} columns"
        )
        
        return df_filtered, table_name

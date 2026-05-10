"""File transfer and data loading module for the patent data pipeline.

This module provides functions for copying TSV files from external storage,
loading data in chunks for memory-efficient processing, and cleaning up
local files after processing.
"""

import logging
from pathlib import Path
from typing import Iterator
import pandas as pd
from pipeline.exceptions import FileTransferError


logger = logging.getLogger('patent_pipeline')


def copy_file_from_external(
    source_path: Path,
    dest_path: Path,
    buffer_size: int = 1024 * 1024
) -> bool:
    """Copy a single TSV file from external HDD to local storage.
    
    Uses buffered I/O for efficient file transfer. Logs progress during
    the copy operation.
    
    Args:
        source_path: Path to source file on external HDD
        dest_path: Path to destination on local storage
        buffer_size: Buffer size for copying in bytes (default 1MB)
    
    Returns:
        True if successful
    
    Raises:
        FileNotFoundError: If source file doesn't exist
        IOError: If copy operation fails
        
    Example:
        >>> source = Path("/mnt/external/patent_data/g_patent.tsv")
        >>> dest = Path("./data_raw/g_patent.tsv")
        >>> success = copy_file_from_external(source, dest)
        >>> print(f"Copy successful: {success}")
    """
    # Validate source file exists
    if not source_path.exists():
        error_msg = f"Source file not found: {source_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)
    
    # Ensure destination directory exists
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        logger.info(f"Starting file transfer: {source_path.name}")
        logger.debug(f"Source: {source_path}")
        logger.debug(f"Destination: {dest_path}")
        logger.debug(f"Buffer size: {buffer_size} bytes")
        
        # Get file size for progress logging
        file_size = source_path.stat().st_size
        bytes_copied = 0
        
        # Copy file using buffered I/O
        with open(source_path, 'rb') as src, open(dest_path, 'wb') as dst:
            while True:
                buffer = src.read(buffer_size)
                if not buffer:
                    break
                dst.write(buffer)
                bytes_copied += len(buffer)
                
                # Log progress every 100MB
                if bytes_copied % (100 * 1024 * 1024) == 0 or bytes_copied == file_size:
                    progress_pct = (bytes_copied / file_size) * 100 if file_size > 0 else 100
                    logger.info(
                        f"Transfer progress: {bytes_copied / (1024 * 1024):.1f}MB / "
                        f"{file_size / (1024 * 1024):.1f}MB ({progress_pct:.1f}%)"
                    )
        
        logger.info(f"File transfer completed: {source_path.name}")
        return True
        
    except IOError as e:
        error_msg = f"File transfer failed for {source_path.name}: {str(e)}"
        logger.error(error_msg)
        raise IOError(error_msg) from e
    except Exception as e:
        error_msg = f"Unexpected error during file transfer: {str(e)}"
        logger.error(error_msg)
        raise IOError(error_msg) from e


def delete_local_file(file_path: Path) -> bool:
    """Delete local file after processing to free disk space.
    
    Args:
        file_path: Path to file to delete
    
    Returns:
        True if successful, False if file doesn't exist or deletion fails
        
    Example:
        >>> file_path = Path("./data_raw/g_patent.tsv")
        >>> success = delete_local_file(file_path)
        >>> print(f"Deletion successful: {success}")
    """
    try:
        if not file_path.exists():
            logger.warning(f"File not found for deletion: {file_path}")
            return False
        
        file_size = file_path.stat().st_size
        file_path.unlink()
        
        logger.info(
            f"Deleted local file: {file_path.name} "
            f"(freed {file_size / (1024 * 1024):.1f}MB)"
        )
        return True
        
    except Exception as e:
        logger.error(f"Failed to delete file {file_path}: {str(e)}")
        return False


def extract_data_chunked(
    file_path: Path,
    chunk_size: int = 10000
) -> Iterator[pd.DataFrame]:
    """Load TSV file in chunks using pandas iterator for memory-efficient processing.
    
    Uses pandas read_csv with chunksize parameter and iterator=True to read
    the file in chunks, yielding DataFrame chunks one at a time. This allows
    processing of large files that don't fit in memory.
    
    Args:
        file_path: Path to TSV file
        chunk_size: Number of rows per chunk (default: 10000)
    
    Yields:
        DataFrame chunks from the TSV file
    
    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file is not TSV format
        
    Example:
        >>> file_path = Path("data_raw/g_patent/g_patent.tsv")
        >>> for chunk_num, chunk_df in enumerate(extract_data_chunked(file_path), 1):
        ...     print(f"Processing chunk {chunk_num} with {len(chunk_df)} rows")
        ...     # Process chunk_df here
    """
    # Validate file exists
    if not file_path.exists():
        error_msg = f"TSV file not found: {file_path}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)
    
    # Validate file is TSV format
    if file_path.suffix.lower() != '.tsv':
        error_msg = f"Expected TSV file (.tsv extension), got: {file_path.suffix}"
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    logger.info(f"Starting chunk-based extraction from: {file_path.name}")
    logger.debug(f"Chunk size: {chunk_size} rows")
    
    try:
        # Use pandas read_csv with iterator=True for chunk-based reading
        chunk_iterator = pd.read_csv(
            file_path,
            sep='\t',
            chunksize=chunk_size,
            iterator=True
        )
        
        chunk_num = 0
        for chunk_df in chunk_iterator:
            chunk_num += 1
            logger.debug(
                f"Loaded chunk {chunk_num}: {len(chunk_df)} rows, "
                f"{chunk_df.memory_usage(deep=True).sum() / (1024 * 1024):.2f}MB"
            )
            yield chunk_df
        
        logger.info(f"Completed extraction: {chunk_num} chunks processed from {file_path.name}")
        
    except pd.errors.ParserError as e:
        error_msg = f"Failed to parse TSV file {file_path.name}: {str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e
    except Exception as e:
        error_msg = f"Error reading TSV file {file_path.name}: {str(e)}"
        logger.error(error_msg)
        raise

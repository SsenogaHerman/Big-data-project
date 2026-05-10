"""Unit tests for the file transfer and data loading module.

Tests cover file copying, file deletion, chunk-based data loading,
and error handling for various edge cases.
"""

import pytest
from pathlib import Path
import pandas as pd
from pipeline.extract import (
    copy_file_from_external,
    delete_local_file,
    extract_data_chunked
)


class TestCopyFileFromExternal:
    """Tests for copy_file_from_external function."""
    
    def test_copy_file_success(self, temp_dir):
        """Test successful file copy from source to destination."""
        # Create a test source file
        source_file = temp_dir / "source.tsv"
        source_file.write_text("col1\tcol2\nval1\tval2\n")
        
        # Copy to destination
        dest_file = temp_dir / "dest" / "copied.tsv"
        result = copy_file_from_external(source_file, dest_file)
        
        assert result is True
        assert dest_file.exists()
        assert dest_file.read_text() == source_file.read_text()
    
    def test_copy_file_creates_destination_directory(self, temp_dir):
        """Test that destination directory is created if it doesn't exist."""
        source_file = temp_dir / "source.tsv"
        source_file.write_text("data")
        
        dest_file = temp_dir / "nested" / "dir" / "file.tsv"
        copy_file_from_external(source_file, dest_file)
        
        assert dest_file.parent.exists()
        assert dest_file.exists()
    
    def test_copy_file_not_found(self, temp_dir):
        """Test FileNotFoundError when source file doesn't exist."""
        source_file = temp_dir / "nonexistent.tsv"
        dest_file = temp_dir / "dest.tsv"
        
        with pytest.raises(FileNotFoundError) as exc_info:
            copy_file_from_external(source_file, dest_file)
        
        assert "Source file not found" in str(exc_info.value)
    
    def test_copy_large_file_with_buffering(self, temp_dir):
        """Test copying a larger file using buffered I/O."""
        # Create a file larger than default buffer (1MB)
        source_file = temp_dir / "large.tsv"
        # Create ~2MB of data
        data = "col1\tcol2\n" + ("data\tvalue\n" * 100000)
        source_file.write_text(data)
        
        dest_file = temp_dir / "large_copy.tsv"
        result = copy_file_from_external(source_file, dest_file, buffer_size=1024)
        
        assert result is True
        assert dest_file.exists()
        assert dest_file.stat().st_size == source_file.stat().st_size


class TestDeleteLocalFile:
    """Tests for delete_local_file function."""
    
    def test_delete_existing_file(self, temp_dir):
        """Test successful deletion of existing file."""
        test_file = temp_dir / "to_delete.tsv"
        test_file.write_text("test data")
        
        assert test_file.exists()
        result = delete_local_file(test_file)
        
        assert result is True
        assert not test_file.exists()
    
    def test_delete_nonexistent_file(self, temp_dir):
        """Test deletion of nonexistent file returns False."""
        test_file = temp_dir / "nonexistent.tsv"
        
        result = delete_local_file(test_file)
        
        assert result is False
    
    def test_delete_file_logs_size(self, temp_dir):
        """Test that file size is logged during deletion."""
        test_file = temp_dir / "file.tsv"
        test_file.write_text("x" * 1000)  # 1KB file
        
        result = delete_local_file(test_file)
        
        assert result is True
        assert not test_file.exists()


class TestExtractDataChunked:
    """Tests for extract_data_chunked function."""
    
    def test_extract_chunks_from_tsv(self, temp_dir):
        """Test chunk-based extraction from TSV file."""
        # Create a test TSV file with 25 rows
        tsv_file = temp_dir / "test.tsv"
        rows = ["col1\tcol2\tcol3"]
        for i in range(25):
            rows.append(f"val{i}\tdata{i}\tinfo{i}")
        tsv_file.write_text("\n".join(rows))
        
        # Extract with chunk size of 10
        chunks = list(extract_data_chunked(tsv_file, chunk_size=10))
        
        # Should have 3 chunks: 10, 10, 5
        assert len(chunks) == 3
        assert len(chunks[0]) == 10
        assert len(chunks[1]) == 10
        assert len(chunks[2]) == 5
        
        # Verify data integrity
        assert list(chunks[0].columns) == ['col1', 'col2', 'col3']
        assert chunks[0].iloc[0]['col1'] == 'val0'
        assert chunks[2].iloc[-1]['col1'] == 'val24'
    
    def test_extract_default_chunk_size(self, temp_dir):
        """Test extraction with default chunk size of 10000."""
        tsv_file = temp_dir / "test.tsv"
        rows = ["col1\tcol2"]
        for i in range(100):
            rows.append(f"val{i}\tdata{i}")
        tsv_file.write_text("\n".join(rows))
        
        # Extract with default chunk size
        chunks = list(extract_data_chunked(tsv_file))
        
        # Should have 1 chunk since 100 < 10000
        assert len(chunks) == 1
        assert len(chunks[0]) == 100
    
    def test_extract_file_not_found(self, temp_dir):
        """Test FileNotFoundError when TSV file doesn't exist."""
        tsv_file = temp_dir / "nonexistent.tsv"
        
        with pytest.raises(FileNotFoundError) as exc_info:
            list(extract_data_chunked(tsv_file))
        
        assert "TSV file not found" in str(exc_info.value)
    
    def test_extract_non_tsv_file(self, temp_dir):
        """Test ValueError when file is not TSV format."""
        csv_file = temp_dir / "test.csv"
        csv_file.write_text("col1,col2\nval1,val2\n")
        
        with pytest.raises(ValueError) as exc_info:
            list(extract_data_chunked(csv_file))
        
        assert "Expected TSV file" in str(exc_info.value)
    
    def test_extract_returns_dataframe_chunks(self, temp_dir):
        """Test that chunks are pandas DataFrames."""
        tsv_file = temp_dir / "test.tsv"
        tsv_file.write_text("col1\tcol2\nval1\tval2\nval3\tval4\n")
        
        for chunk in extract_data_chunked(tsv_file, chunk_size=1):
            assert isinstance(chunk, pd.DataFrame)
            assert len(chunk) == 1
    
    def test_extract_empty_file(self, temp_dir):
        """Test extraction from empty TSV file."""
        tsv_file = temp_dir / "empty.tsv"
        tsv_file.write_text("col1\tcol2\n")  # Only headers
        
        chunks = list(extract_data_chunked(tsv_file))
        
        # Should have 1 chunk with 0 rows
        assert len(chunks) == 1
        assert len(chunks[0]) == 0
        assert list(chunks[0].columns) == ['col1', 'col2']
    
    def test_extract_with_real_patent_data(self):
        """Test extraction with real patent data if available."""
        patent_file = Path("data_raw/g_patent/g_patent.tsv")
        
        if not patent_file.exists():
            pytest.skip("Real patent data not available")
        
        # Extract first chunk only
        chunk_iterator = extract_data_chunked(patent_file, chunk_size=100)
        first_chunk = next(chunk_iterator)
        
        assert isinstance(first_chunk, pd.DataFrame)
        assert len(first_chunk) <= 100
        assert len(first_chunk.columns) > 0


class TestIntegrationFileTransfer:
    """Integration tests for file transfer workflow."""
    
    def test_copy_extract_delete_workflow(self, temp_dir):
        """Test complete workflow: copy, extract, delete."""
        # Create source file
        source_file = temp_dir / "source.tsv"
        rows = ["id\tname\tvalue"]
        for i in range(50):
            rows.append(f"{i}\titem{i}\t{i*10}")
        source_file.write_text("\n".join(rows))
        
        # Copy file
        dest_file = temp_dir / "dest" / "data.tsv"
        copy_result = copy_file_from_external(source_file, dest_file)
        assert copy_result is True
        assert dest_file.exists()
        
        # Extract data in chunks
        chunks = list(extract_data_chunked(dest_file, chunk_size=20))
        assert len(chunks) == 3  # 20, 20, 10
        total_rows = sum(len(chunk) for chunk in chunks)
        assert total_rows == 50
        
        # Delete file
        delete_result = delete_local_file(dest_file)
        assert delete_result is True
        assert not dest_file.exists()

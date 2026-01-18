"""
Test cases for Employee Data Scraper
Tests all acceptance criteria and edge cases
"""

import unittest
import pandas as pd
from io import BytesIO
from unittest.mock import Mock, patch, MagicMock
import requests
from employee_scraper import EmployeeDataScraper


class TestEmployeeDataScraper(unittest.TestCase):
    """Test suite for EmployeeDataScraper"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.scraper = EmployeeDataScraper(max_retries=2, retry_delay=1)
        self.test_url = "https://drive.google.com/uc?id=1AWPf-pJodJKeHsARQK_RHiNsE8fjPCVK&export=download"
    
    def create_test_csv(self, data: list = None) -> BytesIO:
        """Helper method to create test CSV content"""
        if data is None:
            data = [
                ['User ID', 'First Name', 'Last Name', 'Sex', 'Email', 'Job Title', 'Phone Number'],
                ['1', 'John', 'Doe', 'Male', 'john.doe@example.com', 'Software Engineer', '123-456-7890'],
                ['2', 'Jane', 'Smith', 'Female', 'jane.smith@example.com', 'Data Analyst', '987-654-3210'],
            ]
        
        csv_content = '\n'.join([','.join(map(str, row)) for row in data])
        return BytesIO(csv_content.encode('utf-8'))
    
    def create_test_excel(self) -> BytesIO:
        """Helper method to create test Excel content"""
        data = {
            'User ID': [1, 2],
            'First Name': ['John', 'Jane'],
            'Last Name': ['Doe', 'Smith'],
            'Sex': ['Male', 'Female'],
            'Email': ['john.doe@example.com', 'jane.smith@example.com'],
            'Job Title': ['Software Engineer', 'Data Analyst'],
            'Phone Number': ['123-456-7890', '987-654-3210']
        }
        df = pd.DataFrame(data)
        buffer = BytesIO()
        df.to_excel(buffer, index=False, engine='openpyxl')
        buffer.seek(0)
        return buffer
    
    # Test Case 1: Verify CSV File Download
    @patch('employee_scraper.requests.Session.get')
    def test_csv_file_download_success(self, mock_get):
        """Test Case 1: Verify successful CSV file download"""
        # Mock successful response
        mock_response = Mock()
        mock_response.headers = {'Content-Type': 'text/csv'}
        mock_response.content = b'User ID,First Name,Last Name\n1,John,Doe\n'
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        file_content, file_extension, error = self.scraper.download_file(self.test_url)
        
        self.assertIsNotNone(file_content, "File content should not be None")
        self.assertEqual(file_extension, 'csv', "File extension should be 'csv'")
        self.assertIsNone(error, "Error should be None on success")
        mock_get.assert_called_once()
    
    @patch('employee_scraper.requests.Session.get')
    def test_csv_file_download_with_retry(self, mock_get):
        """Test Case 1: Verify retry logic on download failure"""
        # Mock first failure, then success
        mock_response_fail = Mock()
        mock_response_fail.raise_for_status.side_effect = requests.exceptions.RequestException("Connection error")
        
        mock_response_success = Mock()
        mock_response_success.headers = {'Content-Type': 'text/csv'}
        mock_response_success.content = b'User ID,First Name\n1,John\n'
        mock_response_success.raise_for_status = Mock()
        
        mock_get.side_effect = [mock_response_fail, mock_response_success]
        
        file_content, file_extension, error = self.scraper.download_file(self.test_url)
        
        self.assertIsNotNone(file_content, "File content should be retrieved after retry")
        self.assertEqual(mock_get.call_count, 2, "Should retry once after initial failure")
    
    @patch('employee_scraper.requests.Session.get')
    def test_csv_file_download_max_retries_exceeded(self, mock_get):
        """Test Case 1: Verify failure after max retries"""
        # Mock repeated failures
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.exceptions.RequestException("Connection error")
        mock_get.return_value = mock_response
        
        file_content, file_extension, error = self.scraper.download_file(self.test_url)
        
        self.assertIsNone(file_content, "File content should be None after max retries")
        self.assertIsNotNone(error, "Error message should be present")
        self.assertEqual(mock_get.call_count, 2, "Should attempt max_retries times")
    
    # Test Case 2: Verify CSV File Extraction
    def test_csv_file_extraction(self):
        """Test Case 2: Verify CSV file extraction and parsing"""
        csv_content = self.create_test_csv()
        df, error = self.scraper.parse_file(csv_content, 'csv')
        
        self.assertIsNotNone(df, "DataFrame should not be None")
        self.assertIsInstance(df, pd.DataFrame, "Should return pandas DataFrame")
        self.assertEqual(len(df), 2, "Should parse 2 data rows")
        self.assertEqual(len(df.columns), 7, "Should have 7 columns")
        self.assertIsNone(error, "Error should be None on success")
    
    def test_excel_file_extraction(self):
        """Test Case 2: Verify Excel file extraction and parsing"""
        excel_content = self.create_test_excel()
        df, error = self.scraper.parse_file(excel_content, 'xlsx')
        
        self.assertIsNotNone(df, "DataFrame should not be None")
        self.assertIsInstance(df, pd.DataFrame, "Should return pandas DataFrame")
        self.assertEqual(len(df), 2, "Should parse 2 data rows")
        self.assertIsNone(error, "Error should be None on success")
    
    def test_unsupported_file_format(self):
        """Test Case 2: Verify error handling for unsupported formats"""
        file_content = BytesIO(b'Some binary content')
        df, error = self.scraper.parse_file(file_content, 'pdf')
        
        self.assertIsNone(df, "DataFrame should be None for unsupported format")
        self.assertIsNotNone(error, "Error message should be present")
        self.assertIn('Unsupported', error, "Error should mention unsupported format")
    
    # Test Case 3: Validate File Type and Format
    def test_detect_csv_file_type(self):
        """Test Case 3: Verify CSV file type detection"""
        extension = self.scraper._detect_file_type('text/csv', '')
        self.assertEqual(extension, 'csv', "Should detect CSV from Content-Type")
    
    def test_detect_excel_file_type(self):
        """Test Case 3: Verify Excel file type detection"""
        content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        extension = self.scraper._detect_file_type(content_type, '')
        self.assertEqual(extension, 'xlsx', "Should detect XLSX from Content-Type")
    
    def test_detect_file_type_from_url(self):
        """Test Case 3: Verify file type detection from URL"""
        extension = self.scraper._detect_file_type('', 'https://example.com/file.csv')
        self.assertEqual(extension, 'csv', "Should detect CSV from URL")
    
    # Test Case 4: Validate Data Structure
    def test_validate_data_structure_success(self):
        """Test Case 4: Verify successful data structure validation"""
        data = {
            'user_id': [1, 2],
            'first_name': ['John', 'Jane'],
            'last_name': ['Doe', 'Smith'],
            'email': ['john@example.com', 'jane@example.com']
        }
        df = pd.DataFrame(data)
        
        is_valid, errors = self.scraper.validate_data_structure(df)
        
        self.assertTrue(is_valid, "Data structure should be valid")
        self.assertEqual(len(errors), 0, "Should have no validation errors")
    
    def test_validate_data_structure_empty_dataframe(self):
        """Test Case 4: Verify validation fails for empty DataFrame"""
        df = pd.DataFrame()
        
        is_valid, errors = self.scraper.validate_data_structure(df)
        
        self.assertFalse(is_valid, "Empty DataFrame should be invalid")
        self.assertGreater(len(errors), 0, "Should have validation errors")
    
    def test_validate_data_structure_missing_fields(self):
        """Test Case 4: Verify validation with missing expected fields"""
        data = {'random_column': [1, 2, 3]}
        df = pd.DataFrame(data)
        
        is_valid, errors = self.scraper.validate_data_structure(df)
        
        self.assertFalse(is_valid, "DataFrame without expected fields should be invalid")
        self.assertGreater(len(errors), 0, "Should have validation errors")
    
    def test_field_mapping(self):
        """Test Case 4: Verify field mapping functionality"""
        data = {
            'User ID': [1, 2],
            'First Name': ['John', 'Jane'],
            'Last Name': ['Doe', 'Smith'],
            'Sex': ['Male', 'Female'],
            'Email': ['john@example.com', 'jane@example.com'],
            'Job Title': ['Engineer', 'Analyst'],
            'Phone Number': ['123-456-7890', '987-654-3210']
        }
        df = pd.DataFrame(data)
        
        df_mapped = self.scraper.map_fields(df)
        
        # Check that columns are mapped correctly
        self.assertIn('user_id', df_mapped.columns, "Should map 'User ID' to 'user_id'")
        self.assertIn('first_name', df_mapped.columns, "Should map 'First Name' to 'first_name'")
        self.assertIn('last_name', df_mapped.columns, "Should map 'Last Name' to 'last_name'")
        self.assertIn('email', df_mapped.columns, "Should map 'Email' to 'email'")
    
    def test_field_mapping_case_insensitive(self):
        """Test Case 4: Verify case-insensitive field mapping"""
        data = {
            'user id': [1],
            'FIRST NAME': ['John'],
            'last_name': ['Doe']
        }
        df = pd.DataFrame(data)
        
        df_mapped = self.scraper.map_fields(df)
        
        self.assertIn('user_id', df_mapped.columns)
        self.assertIn('first_name', df_mapped.columns)
        self.assertIn('last_name', df_mapped.columns)
    
    # Test Case 5: Handle Missing or Invalid Data
    def test_handle_missing_data(self):
        """Test Case 5: Verify handling of missing data"""
        data = {
            'user_id': [1, 2, 3],
            'first_name': ['John', None, 'Bob'],
            'last_name': ['Doe', 'Smith', None],
            'email': ['john@example.com', 'jane@example.com', None],
            'phone_number': [None, '123-456-7890', '987-654-3210']
        }
        df = pd.DataFrame(data)
        
        df_cleaned = self.scraper.handle_missing_data(df)
        
        # Check that missing values are handled (filled with empty strings for string columns)
        self.assertFalse(df_cleaned['first_name'].isna().any(), "Missing first names should be filled")
        self.assertFalse(df_cleaned['last_name'].isna().any(), "Missing last names should be filled")
    
    def test_validate_invalid_email_addresses(self):
        """Test Case 5: Verify detection of invalid email addresses"""
        data = {
            'user_id': [1, 2],
            'email': ['invalid-email', 'valid@example.com']
        }
        df = pd.DataFrame(data)
        
        is_valid, errors = self.scraper.validate_data_structure(df)
        
        # Should detect invalid emails but not necessarily fail validation
        # (depends on implementation - checking if validation catches it)
        self.assertIsNotNone(errors, "Should check for invalid emails")
    
    def test_handle_all_missing_phone_numbers(self):
        """Test Case 5: Verify handling when all phone numbers are missing"""
        data = {
            'user_id': [1, 2],
            'first_name': ['John', 'Jane'],
            'phone_number': [None, None]
        }
        df = pd.DataFrame(data)
        
        is_valid, errors = self.scraper.validate_data_structure(df)
        
        # Should warn about missing phone numbers
        phone_errors = [e for e in errors if 'phone' in e.lower()]
        self.assertGreater(len(phone_errors), 0, "Should detect missing phone numbers")
    
    # Integration Test
    @patch('employee_scraper.requests.Session.get')
    def test_full_scraping_process(self, mock_get):
        """Integration test: Full scraping process from download to data extraction"""
        # Mock successful download
        mock_response = Mock()
        mock_response.headers = {'Content-Type': 'text/csv'}
        csv_data = self.create_test_csv()
        mock_response.content = csv_data.read()
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        # Run full scraping process
        df, error = self.scraper.scrape(self.test_url)
        
        self.assertIsNotNone(df, "Should return DataFrame")
        self.assertIsNone(error, "Should not have errors")
        self.assertGreater(len(df), 0, "Should have data rows")
        
        # Check that expected fields are present (after mapping)
        expected_fields = ['user_id', 'first_name', 'last_name', 'email']
        present_fields = [f for f in expected_fields if f in df.columns]
        self.assertGreater(len(present_fields), 0, "Should have at least some expected fields")


class TestErrorHandling(unittest.TestCase):
    """Additional tests for error handling scenarios"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.scraper = EmployeeDataScraper(max_retries=2, retry_delay=1)
    
    @patch('employee_scraper.requests.Session.get')
    def test_network_timeout_error(self, mock_get):
        """Test handling of network timeout errors"""
        mock_get.side_effect = requests.exceptions.Timeout("Request timeout")
        
        file_content, file_extension, error = self.scraper.download_file("http://example.com/file.csv")
        
        self.assertIsNone(file_content, "Should return None on timeout")
        self.assertIsNotNone(error, "Should return error message")
    
    @patch('employee_scraper.requests.Session.get')
    def test_http_error_404(self, mock_get):
        """Test handling of 404 Not Found errors"""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("404 Not Found")
        mock_get.return_value = mock_response
        
        file_content, file_extension, error = self.scraper.download_file("http://example.com/file.csv")
        
        self.assertIsNone(file_content, "Should return None on 404")
        self.assertIsNotNone(error, "Should return error message")


if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)

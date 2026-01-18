"""
Employee Data Scraper from Google Drive
Downloads and parses employee data from Google Drive files (CSV, Excel)
"""

import os
import logging
import time
import requests
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import pandas as pd
from io import BytesIO

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class EmployeeDataScraper:
    """Scraper for downloading and parsing employee data from Google Drive"""
    
    # Expected field mappings
    FIELD_MAPPINGS = {
        'user_id': ['user id', 'userid', 'id', 'employee id', 'employee_id'],
        'first_name': ['first name', 'firstname', 'first_name', 'fname'],
        'last_name': ['last name', 'lastname', 'last_name', 'lname'],
        'sex': ['sex', 'gender'],
        'email': ['email', 'email address', 'email_address'],
        'job_title': ['job title', 'jobtitle', 'job_title', 'position', 'title'],
        'phone_number': ['phone number', 'phonenumber', 'phone_number', 'phone', 'mobile']
    }
    
    def __init__(self, max_retries: int = 3, retry_delay: int = 5):
        """
        Initialize the scraper
        
        Args:
            max_retries: Maximum number of retry attempts for failed downloads
            retry_delay: Delay in seconds between retries
        """
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def download_file(self, url: str) -> Tuple[Optional[BytesIO], Optional[str], Optional[str]]:
        """
        Download file from Google Drive URL with retry logic
        
        Args:
            url: Google Drive download URL
            
        Returns:
            Tuple of (file_content, file_extension, error_message)
            Returns (None, None, error_message) on failure
        """
        logger.info(f"Attempting to download file from: {url}")
        
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.get(url, timeout=30, stream=True)
                response.raise_for_status()
                
                # Determine file type from Content-Type header or URL
                content_type = response.headers.get('Content-Type', '')
                file_extension = self._detect_file_type(content_type, url)
                
                if not file_extension:
                    error_msg = "Unable to determine file type from response"
                    logger.error(error_msg)
                    return None, None, error_msg
                
                # Read file content into memory
                file_content = BytesIO(response.content)
                logger.info(f"Successfully downloaded file (type: {file_extension})")
                return file_content, file_extension, None
                
            except requests.exceptions.RequestException as e:
                error_msg = f"Download attempt {attempt} failed: {str(e)}"
                logger.warning(error_msg)
                
                if attempt < self.max_retries:
                    logger.info(f"Retrying in {self.retry_delay} seconds...")
                    time.sleep(self.retry_delay)
                else:
                    final_error = f"Failed to download file after {self.max_retries} attempts: {str(e)}"
                    logger.error(final_error)
                    return None, None, final_error
        
        return None, None, "Maximum retry attempts exceeded"
    
    def _detect_file_type(self, content_type: str, url: str) -> Optional[str]:
        """
        Detect file type from Content-Type header or URL
        
        Args:
            content_type: HTTP Content-Type header value
            url: File URL
            
        Returns:
            File extension (e.g., 'csv', 'xlsx') or None
        """
        # Check Content-Type header
        if 'text/csv' in content_type or 'application/csv' in content_type:
            return 'csv'
        elif 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' in content_type:
            return 'xlsx'
        elif 'application/vnd.ms-excel' in content_type:
            return 'xls'
        elif 'application/vnd.google-apps.spreadsheet' in content_type:
            return 'xlsx'  # Google Sheets exports as Excel
        
        # Fallback: check URL
        url_lower = url.lower()
        if '.csv' in url_lower:
            return 'csv'
        elif '.xlsx' in url_lower:
            return 'xlsx'
        elif '.xls' in url_lower:
            return 'xls'
        
        # Default to CSV if uncertain (most common for employee data)
        logger.warning("File type uncertain, defaulting to CSV")
        return 'csv'
    
    def parse_file(self, file_content: BytesIO, file_extension: str) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """
        Parse file content into pandas DataFrame
        
        Args:
            file_content: File content as BytesIO
            file_extension: File extension (csv, xlsx, xls)
            
        Returns:
            Tuple of (DataFrame, error_message)
        """
        try:
            file_content.seek(0)  # Reset file pointer
            
            if file_extension == 'csv':
                df = pd.read_csv(file_content, encoding='utf-8')
            elif file_extension in ['xlsx', 'xls']:
                df = pd.read_excel(file_content, engine='openpyxl' if file_extension == 'xlsx' else None)
            else:
                error_msg = f"Unsupported file format: {file_extension}"
                logger.error(error_msg)
                return None, error_msg
            
            logger.info(f"Successfully parsed file. Found {len(df)} rows and {len(df.columns)} columns")
            return df, None
            
        except Exception as e:
            error_msg = f"Error parsing file: {str(e)}"
            logger.error(error_msg)
            return None, error_msg
    
    def map_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Map DataFrame columns to standardized field names
        
        Args:
            df: Input DataFrame with potentially varying column names
            
        Returns:
            DataFrame with standardized column names
        """
        column_mapping = {}
        df_columns_lower = {col.lower().strip(): col for col in df.columns}
        
        # Find matching columns for each expected field
        for standard_field, possible_names in self.FIELD_MAPPINGS.items():
            for possible_name in possible_names:
                if possible_name in df_columns_lower:
                    column_mapping[df_columns_lower[possible_name]] = standard_field
                    logger.info(f"Mapped column '{df_columns_lower[possible_name]}' to '{standard_field}'")
                    break
        
        # Rename columns
        df_mapped = df.rename(columns=column_mapping)
        
        # Log missing fields
        missing_fields = set(self.FIELD_MAPPINGS.keys()) - set(df_mapped.columns)
        if missing_fields:
            logger.warning(f"Missing expected fields: {missing_fields}")
        
        return df_mapped
    
    def validate_data_structure(self, df: pd.DataFrame) -> Tuple[bool, List[str]]:
        """
        Validate that the DataFrame has the expected structure
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check if DataFrame is empty
        if df.empty:
            errors.append("DataFrame is empty - no employee data found")
        
        # Check for required fields (at least some should be present)
        expected_fields = set(self.FIELD_MAPPINGS.keys())
        present_fields = set(df.columns)
        
        if len(present_fields.intersection(expected_fields)) == 0:
            errors.append("No expected employee data fields found in the file")
        
        # Validate data types and content
        if 'email' in df.columns:
            # Basic email validation
            invalid_emails = df[df['email'].notna()]['email'].astype(str).apply(
                lambda x: '@' not in x if pd.notna(x) else False
            )
            if invalid_emails.any():
                errors.append(f"Found {invalid_emails.sum()} rows with potentially invalid email addresses")
        
        if 'phone_number' in df.columns:
            # Check if phone numbers are present
            empty_phones = df['phone_number'].isna().sum()
            if empty_phones == len(df):
                errors.append("All phone numbers are missing")
        
        is_valid = len(errors) == 0
        return is_valid, errors
    
    def handle_missing_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle missing or invalid data in the DataFrame
        
        Args:
            df: DataFrame with potentially missing data
            
        Returns:
            Cleaned DataFrame
        """
        # Log missing data statistics
        for col in df.columns:
            missing_count = df[col].isna().sum()
            if missing_count > 0:
                logger.warning(f"Column '{col}' has {missing_count} missing values ({missing_count/len(df)*100:.1f}%)")
        
        # Fill missing values with empty strings for string columns
        string_columns = df.select_dtypes(include=['object']).columns
        df[string_columns] = df[string_columns].fillna('')
        
        # Log rows with critical missing data
        critical_fields = ['first_name', 'last_name', 'email']
        present_critical = [f for f in critical_fields if f in df.columns]
        
        if present_critical:
            rows_with_missing_critical = df[df[present_critical].isna().any(axis=1)]
            if len(rows_with_missing_critical) > 0:
                logger.warning(f"Found {len(rows_with_missing_critical)} rows with missing critical fields")
        
        return df
    
    def scrape(self, url: str) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """
        Main method to scrape employee data from Google Drive URL
        
        Args:
            url: Google Drive download URL
            
        Returns:
            Tuple of (DataFrame with employee data, error_message)
        """
        logger.info("Starting employee data scraping process")
        
        # Step 1: Download file
        file_content, file_extension, error = self.download_file(url)
        if error:
            return None, error
        
        # Step 2: Parse file
        df, error = self.parse_file(file_content, file_extension)
        if error:
            return None, error
        
        # Step 3: Map fields to standard names
        df_mapped = self.map_fields(df)
        
        # Step 4: Validate data structure
        is_valid, validation_errors = self.validate_data_structure(df_mapped)
        if not is_valid:
            error_msg = f"Data validation failed: {', '.join(validation_errors)}"
            logger.error(error_msg)
            return None, error_msg
        
        # Step 5: Handle missing data
        df_cleaned = self.handle_missing_data(df_mapped)
        
        logger.info(f"Scraping completed successfully. Processed {len(df_cleaned)} employee records")
        return df_cleaned, None


def main():
    """Main function to run the scraper"""
    url = "https://drive.google.com/uc?id=1AWPf-pJodJKeHsARQK_RHiNsE8fjPCVK&export=download"
    
    scraper = EmployeeDataScraper(max_retries=3, retry_delay=5)
    df, error = scraper.scrape(url)
    
    if error:
        print(f"Error: {error}")
        return 1
    
    # Display results
    print(f"\nSuccessfully scraped {len(df)} employee records")
    print("\nFirst few records:")
    print(df.head())
    
    # Save to CSV
    output_file = "employee_data_output.csv"
    df.to_csv(output_file, index=False)
    print(f"\nData saved to {output_file}")
    
    return 0


if __name__ == "__main__":
    exit(main())

# Employee Data Scraper

A Python scraper for downloading and parsing employee data from Google Drive files (CSV, Excel formats).

## Features

- **File Download**: Downloads files from Google Drive URLs with automatic retry logic
- **Multiple Format Support**: Supports CSV, Excel (.xlsx, .xls) file formats
- **Intelligent Field Mapping**: Automatically maps varying column names to standardized fields
- **Data Validation**: Validates data structure and content quality
- **Error Handling**: Comprehensive error handling with retry mechanisms and detailed logging
- **Missing Data Handling**: Gracefully handles missing or invalid data

## Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

Run the scraper with the default Google Drive URL:

```bash
python employee_scraper.py
```

### Programmatic Usage

```python
from employee_scraper import EmployeeDataScraper

# Initialize scraper
scraper = EmployeeDataScraper(max_retries=3, retry_delay=5)

# Scrape employee data
url = "https://drive.google.com/uc?id=YOUR_FILE_ID&export=download"
df, error = scraper.scrape(url)

if error:
    print(f"Error: {error}")
else:
    print(f"Successfully scraped {len(df)} employee records")
    print(df.head())
```

## Expected Data Fields

The scraper maps data to the following standardized fields:

- **user_id**: Employee/User ID
- **first_name**: First name
- **last_name**: Last name
- **sex**: Gender/Sex
- **email**: Email address
- **job_title**: Job title/Position
- **phone_number**: Phone number

The scraper automatically recognizes various column name variations (case-insensitive):
- `User ID`, `userid`, `id`, `employee_id`
- `First Name`, `firstname`, `first_name`, `fname`
- `Last Name`, `lastname`, `last_name`, `lname`
- `Email`, `email address`, `email_address`
- `Job Title`, `jobtitle`, `job_title`, `position`
- `Phone Number`, `phonenumber`, `phone_number`, `phone`

## Output

The scraper outputs:
1. **Console output**: Summary of scraped data and first few records
2. **CSV file**: `employee_data_output.csv` with all scraped data
3. **Log file**: `scraper.log` with detailed execution logs

## Error Handling

The scraper includes robust error handling:

- **Download Failures**: Automatically retries failed downloads (configurable retry count and delay)
- **Invalid File Formats**: Detects and reports unsupported file formats
- **Data Validation**: Validates data structure and reports missing or invalid fields
- **Missing Data**: Logs warnings for missing data but continues processing

## Running Tests

Run all test cases:

```bash
python test_employee_scraper.py
```

Or with verbose output:

```bash
python -m unittest test_employee_scraper -v
```

## Test Cases

The test suite covers all acceptance criteria:

1. **Test Case 1**: Verify CSV File Download
   - Successful download
   - Retry logic on failures
   - Max retries exceeded handling

2. **Test Case 2**: Verify CSV File Extraction
   - CSV parsing
   - Excel parsing
   - Unsupported format handling

3. **Test Case 3**: Validate File Type and Format
   - File type detection from Content-Type header
   - File type detection from URL
   - Excel format detection

4. **Test Case 4**: Validate Data Structure
   - Successful validation
   - Empty DataFrame handling
   - Missing fields detection
   - Field mapping functionality

5. **Test Case 5**: Handle Missing or Invalid Data
   - Missing data handling
   - Invalid email detection
   - Missing phone numbers handling

## Configuration

You can customize the scraper behavior:

```python
scraper = EmployeeDataScraper(
    max_retries=5,      # Number of retry attempts (default: 3)
    retry_delay=10      # Delay between retries in seconds (default: 5)
)
```

## Logging

Logs are written to both:
- **Console**: Real-time execution information
- **File**: `scraper.log` for detailed debugging

Log levels:
- **INFO**: General execution information
- **WARNING**: Non-critical issues (missing fields, missing data)
- **ERROR**: Critical errors (download failures, parsing errors)

## Requirements

- Python 3.7+
- requests >= 2.31.0
- pandas >= 2.0.0
- openpyxl >= 3.1.0 (for Excel support)
- xlrd >= 2.0.1 (for older Excel format support)

## License

This project is provided as-is for the specified use case.

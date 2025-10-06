# RMP LAZARD - Automated Data Extraction

Automated solution for downloading Lazard Asset Management fact sheets and extracting portfolio data into structured Excel files.

## Features

- **Automated PDF Download**: Scrapes Lazard website to download latest fact sheet
- **Data Extraction**: Extracts Portfolio Characteristics and Country Weights from PDF
- **Semantic Mapping**: Maps extracted data to 128-column Excel template
- **Dual Output**: Generates both DATA and META Excel files

## Project Structure

```
RMP LAZARD/
├── orchestrator.py          # Main entry point - runs entire workflow
├── main.py                  # Step 1: Downloads PDF from Lazard website
├── map1.py                  # Step 2: Extracts data and maps to Excel
├── config_headers.py        # Template configuration (128 columns)
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Ensure Google Chrome browser is installed (ChromeDriver auto-downloads)

## Usage

### Option 1: Run Complete Workflow (Recommended)
```bash
python orchestrator.py
```

### Option 2: Run Steps Individually
```bash
# Step 1: Download PDF
python main.py

# Step 2: Extract and map data
python map1.py
```

## Configuration

### Headless Mode (main.py)
```python
HEADLESS_MODE = True  # Browser hidden (True) or visible (False)
```

### Template Headers (config_headers.py)
- `HEADERS_ROW1`: 128 column codes
- `HEADERS_ROW2`: 128 column descriptions
- `COUNTRY_CODE_MAP`: Country name to code mapping

## Output Files

The scripts generate timestamped Excel files:

- `RMP_LAZARD_DATA_YYYYMMDD.xlsx` - Extracted portfolio data (128 columns)
- `RMP_LAZARD_META_YYYYMMDD.xlsx` - Metadata file with release date

### Data Structure

**Row 1**: Column codes (RMP.LAZARD.*)
**Row 2**: Column descriptions (Portfolio Characteristics: Fund: Yield to Maturity)
**Row 3**: Extracted data values

### Extracted Data

1. **Portfolio Characteristics** (10 columns)
   - Yield to Maturity (Fund & Index)
   - Current Yield (Fund & Index)
   - Duration (Fund & Index)
   - Average Maturity (Fund & Index)
   - Average Coupon (Fund & Index)

2. **Local Duration Active Country Weights** (~30 columns)
   - Country Fund, Index, Relative Weight values

3. **Local Currency Active Country Weights** (~30 columns)
   - Country Fund, Index, Relative Weight values

## Current Coverage

✓ **70/127 columns** populated (55% coverage)
✗ **57 columns** empty (countries not in PDF Top 5 tables)

## Workflow

1. **orchestrator.py** calls:
   - `main.py` → Downloads PDF to script directory
   - `map1.py` → Extracts data and creates Excel files

2. **Data Flow**:
   ```
   Website → PDF → Text Extraction → Semantic Mapping → Excel Template
   ```

## Technical Details

- **Web Scraping**: Uses undetected_chromedriver with Selenium
- **PDF Parsing**: PyPDF2 with custom number extraction (handles spaces in decimals)
- **Mapping Logic**: Semantic relationship-based mapping via HEADERS_ROW2 descriptions
- **Excel Generation**: pandas + openpyxl

## Error Handling

- Auto-detects Chrome/ChromeDriver version mismatches
- UTF-8 encoding for Windows console
- Handles PDF decimal formatting issues ("7 .2" → 7.2)
- Validates report date extraction

## Notes

- Downloads save to script directory
- PDF must contain "Portfolio Characteristics" and "Local Duration/Currency Active Country Weights" tables
- Report date extracted from PDF (format: YYYY-MM)
- Template structure matches RMP_LAZARD_DATA_YYYYMMDD.xlsx format

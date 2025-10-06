import PyPDF2
import re
import pandas as pd
from datetime import datetime
import os
import glob
import sys
import io
from config_headers import HEADERS_ROW1, HEADERS_ROW2, COUNTRY_CODE_MAP

# Fix Unicode encoding for Windows console to prevent display errors
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

DATASET_NAME = "RMP_LAZARD"

def clean_number(num_str):
    """Clean a single number string by removing spaces and non-breaking spaces."""
    return num_str.replace(' ', '').replace('\xa0', '')

def extract_numbers_from_line(line):
    """Extract all numbers from a line, handling potential spaces within decimals."""
    pattern = r'([-]?\d+(?:\s*\.\s*\d+)?)'
    matches = re.findall(pattern, line)
    return [clean_number(m) for m in matches]

def extract_pdf_text(pdf_path):
    """Extract text from all pages of a PDF file into a dictionary."""
    print(f"Reading PDF: {pdf_path}")
    with open(pdf_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        pages = {page_num + 1: page_reader.extract_text() for page_num, page_reader in enumerate(pdf_reader.pages)}
    return pages

def extract_report_date(pages):
    """Extract the report date from the first page of the PDF."""
    text = pages.get(1, '')
    match = re.search(r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})', text, re.IGNORECASE)
    if match:
        month_name = match.group(1).lower()
        year = match.group(2)
        month_map = {
            'january': '01', 'february': '02', 'march': '03', 'april': '04',
            'may': '05', 'june': '06', 'july': '07', 'august': '08',
            'september': '09', 'october': '10', 'november': '11', 'december': '12'
        }
        month = month_map.get(month_name)
        if month:
            report_date = f"{year}-{month}"
            print(f"✓ Report Date: {report_date}")
            return report_date
    print("✗ Could not extract report date")
    return None

def extract_portfolio_characteristics(pages):
    """
    Finds and extracts Portfolio Characteristics from any page in the document.
    """
    print("\n=== Extracting Portfolio Characteristics ===")
    data = {}
    
    for page_num, text in pages.items():
        if "Portfolio Characteristics" in text:
            print(f"  ✓ Found table on page {page_num}")
            table_text_match = re.search(r'Portfolio Characteristics(.*?)(?=Local Duration|Quality Distribution|$)', text, re.DOTALL | re.IGNORECASE)
            if not table_text_match:
                continue

            lines = table_text_match.group(1).strip().split('\n')
            for line in lines:
                metric_name_match = re.match(r'^\s*([A-Za-z\s()%/]+)', line)
                numbers = extract_numbers_from_line(line)

                if metric_name_match and len(numbers) >= 2:
                    metric_name = metric_name_match.group(1).strip()
                    if 'Quality' in metric_name:
                        continue
                    
                    fund_val = float(numbers[-2])
                    index_val = float(numbers[-1])

                    if 'Average Maturity' in metric_name:
                        if fund_val > 20: fund_val /= 10.0
                        if index_val > 20: index_val /= 10.0
                        print(f"    -> Applied correction for Average Maturity typo.")

                    data[metric_name] = {'Fund': fund_val, 'Index': index_val}
                    print(f"  ✓ {metric_name}: Fund={fund_val}, Index={index_val}")
            return data # Return once the table is found and processed
            
    print("  ✗ Portfolio Characteristics table not found in the document.")
    return data

def extract_country_weights_table(pages, table_name):
    """
    Finds and extracts a country weights table from any page in the document.
    """
    print(f"\n=== Extracting {table_name} ===")
    countries_data = {}
    
    for page_num, text in pages.items():
        if table_name in text:
            print(f"  ✓ Found table on page {page_num}")
            pattern = rf"{re.escape(table_name)}(.*?)(?=Local Currency|Local Duration|This Fund is actively|$)"
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if not match:
                continue

            lines = match.group(1).strip().split('\n')
            for line in lines:
                numbers = extract_numbers_from_line(line)
                if len(numbers) == 3:
                    first_num_raw_match = re.search(r'([-]?\d+(?:\s*\.\s*\d+)?)', line)
                    if not first_num_raw_match:
                        continue
                    first_num_pos = first_num_raw_match.start()
                    country = line[:first_num_pos].strip()
                    
                    if len(country) < 3 or 'weight' in country.lower():
                        continue

                    country_code = COUNTRY_CODE_MAP.get(country, country)

                    countries_data[country_code] = {
                        'fund': float(numbers[0]),
                        'index': float(numbers[1]),
                        'relative': float(numbers[2])
                    }
                    print(f"  ✓ {country_code}: Fund={float(numbers[0])}, Index={float(numbers[1])}, Relative={float(numbers[2])}")
            
            print(f"  → Total: {len(countries_data)} countries")
            return countries_data # Return once the table is found and processed

    print(f"  ✗ Table '{table_name}' not found in the document.")
    return countries_data

def create_data_row(report_date, extracted_data):
    """
    Creates a data row by semantically mapping extracted data based on the config file.
    The output order is strictly determined by the order in HEADERS_ROW2.
    """
    print("\n=== Mapping Data to Excel Columns (Semantic Method) ===")
    data_row = [report_date]
    matched_count = 0

    for description in HEADERS_ROW2[1:]:
        parts = [p.strip() for p in description.split(':')]
        value = ''
        try:
            table_name, group, item_name = parts
            
            table_data = extracted_data.get(table_name, {})
            
            if table_name == 'Portfolio Characteristics':
                for pdf_metric_key, values in table_data.items():
                    if pdf_metric_key.startswith(item_name):
                        value = values.get(group, '')
                        break
            
            elif 'Country Weights' in table_name:
                group_key = group.lower().replace(' ', '')
                if group_key == 'relativeweight': group_key = 'relative'
                item_code = COUNTRY_CODE_MAP.get(item_name, item_name)
                value = table_data.get(item_code, {}).get(group_key, '')

        except (KeyError, IndexError, TypeError):
            pass
        
        if value != '':
            matched_count += 1
        data_row.append(value)

    print(f"✓ Data row created with {len(data_row)} columns.")
    print(f"  → Populated: {matched_count} columns")
    print(f"  → Empty: {len(data_row) - matched_count - 1} columns")
    return data_row

def create_excel_files(data_row, output_dir):
    """Creates DATA and META Excel files, ensuring the output matches the defined headers."""
    if not data_row:
        print("✗ No data row to write. Skipping Excel file creation.")
        return None, None

    print("\n=== Creating Excel Files ===")
    # Use the header lists directly to ensure a consistent number of columns
    df_data = pd.DataFrame([HEADERS_ROW1, HEADERS_ROW2, data_row])
    
    timestamp = datetime.now().strftime("%Y%m%d")
    data_filename = f"{DATASET_NAME}_DATA_{timestamp}.xlsx"
    data_path = os.path.join(output_dir, data_filename)
    df_data.to_excel(data_path, index=False, header=False, sheet_name='Sheet1')
    print(f"✓ DATA file created: {data_filename}")

    meta_data = {'NEXT_RELEASE_DATE': ['TBD']}
    df_meta = pd.DataFrame(meta_data)
    meta_filename = f"{DATASET_NAME}_META_{timestamp}.xlsx"
    meta_path = os.path.join(output_dir, meta_filename)
    df_meta.to_excel(meta_path, index=False, sheet_name='Sheet1')
    print(f"✓ META file created: {meta_filename}")
    return data_path, meta_path

def main():
    """Main execution function to orchestrate the PDF extraction and mapping process."""
    print("=" * 70)
    print("RMP LAZARD - PDF Data Extraction & Semantic Mapping")
    print("=" * 70)

    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        script_dir = os.getcwd() 
        
    pdf_files = glob.glob(os.path.join(script_dir, "Lazard*FactSheet*.pdf"))
    if not pdf_files:
        print(f"✗ No Lazard FactSheet PDF found in the directory: {script_dir}")
        return

    pdf_path = max(pdf_files, key=os.path.getmtime)
    print(f"✓ Using latest PDF: {os.path.basename(pdf_path)}\n")

    pages = extract_pdf_text(pdf_path)
    report_date = extract_report_date(pages)
    if not report_date:
        print("\n✗ Critical error: Report date not found. Cannot proceed.")
        return

    # Master dictionary to hold all extracted data
    master_extracted_data = {
        'Portfolio Characteristics': extract_portfolio_characteristics(pages),
        'Local Duration Active Country Weights': extract_country_weights_table(pages, "Local Duration Active Country Weights"),
        'Local Currency Active Country Weights': extract_country_weights_table(pages, "Local Currency Active Country Weights"),
    }

    final_data_row = create_data_row(report_date, master_extracted_data)
    create_excel_files(final_data_row, script_dir)

    print("\n" + "=" * 70)
    print("✓ PROCESS COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ An unexpected error occurred: {type(e).__name__}")
        print(f"   Details: {e}")
        import traceback
        traceback.print_exc()

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, SessionNotCreatedException
import time
import sys
import io

# Fix Unicode encoding for Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# ========== CONFIGURATION ==========
HEADLESS_MODE = True  # Set to True to run browser in headless mode (hidden)
# ==================================

def initialize_driver_with_retry(max_attempts=3):
    """Initialize Chrome driver with automatic version handling and retry logic"""

    def create_options():
        """Create fresh ChromeOptions (cannot be reused)"""
        import os

        # Get the directory where the script is located
        download_dir = os.path.dirname(os.path.abspath(__file__))

        options = uc.ChromeOptions()
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')

        # Enable headless mode if configured
        if HEADLESS_MODE:
            options.add_argument('--headless=new')
            print("Running in HEADLESS mode (browser hidden)")
        else:
            print("Running in VISIBLE mode (browser shown)")

        # Set download preferences to save in script directory
        prefs = {
            "download.default_directory": download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        options.add_experimental_option("prefs", prefs)

        print(f"Downloads will be saved to: {download_dir}")

        return options

    # First, try to detect the current Chrome version and use it
    import re
    try:
        print("Attempting to initialize with auto-detected Chrome version...")
        driver = uc.Chrome(options=create_options(), version_main=None, use_subprocess=True)
        print("✓ Chrome driver initialized successfully!")
        return driver
    except SessionNotCreatedException as e:
        error_msg = str(e)
        print(f"✗ Version mismatch detected: {error_msg[:150]}...")

        # Extract version numbers from error
        if "only supports Chrome version" in error_msg or "Current browser version is" in error_msg:
            versions = re.findall(r'version (?:is )?(\d+)', error_msg)
            if len(versions) >= 1:
                # The last version in the error is usually the current browser version
                current_version = int(versions[-1])
                print(f"  Detected browser version: {current_version}")
                print(f"  Attempting to download matching ChromeDriver version {current_version}...")

                try:
                    driver = uc.Chrome(
                        options=create_options(),
                        version_main=current_version,
                        use_subprocess=True
                    )
                    print("✓ Chrome driver initialized with matching version!")
                    return driver
                except Exception as e2:
                    print(f"✗ Failed with version {current_version}: {str(e2)[:150]}")
    except Exception as e:
        print(f"✗ Initial attempt failed: {type(e).__name__}: {str(e)[:150]}")

    # Try alternative strategies
    strategies = [
        {'version_main': None, 'use_subprocess': False},
        {'use_subprocess': True},
    ]

    for attempt in range(max_attempts):
        for strategy_idx, strategy in enumerate(strategies):
            try:
                print(f"\nAttempt {attempt + 1}/{max_attempts}, Strategy {strategy_idx + 1}/{len(strategies)}")
                print(f"  Using strategy: {strategy}")

                driver = uc.Chrome(options=create_options(), **strategy)
                print("✓ Chrome driver initialized successfully!")
                return driver

            except Exception as e:
                print(f"✗ Failed: {type(e).__name__}: {str(e)[:150]}")
                if attempt == max_attempts - 1 and strategy_idx == len(strategies) - 1:
                    raise
                time.sleep(1)

    raise Exception("Failed to initialize Chrome driver after all attempts")

def scrape_lazard_data():
    driver = None

    try:
        # Initialize driver with automatic version handling
        driver = initialize_driver_with_retry()

        # Navigate to the URL
        url = "https://www.lazardassetmanagement.com/uk/en_gb/investment-solutions/how-to-invest/17/408?shareClass=1241"
        print(f"\nNavigating to {url}...")
        driver.get(url)

        # Wait for page to load
        print("Waiting for page to load...")
        time.sleep(5)

        # Wait for elements
        wait = WebDriverWait(driver, 20)

        # STEP 1: Select Europe Region
        print("\n=== STEP 1: Selecting Europe Region ===")

        # First, click the main select button to open the dropdown
        try:
            main_button = driver.find_element(By.CSS_SELECTOR, "button.cmp-languagenavigation__custom-select")
            print(f"✓ Found main dropdown button, current text: '{main_button.text}'")
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", main_button)
            time.sleep(0.5)

            driver.execute_script("arguments[0].click();", main_button)
            print("✓ Clicked to open region dropdown")
            time.sleep(1)
        except Exception as e:
            print(f"✗ Could not open dropdown: {str(e)[:150]}")

        # Now find and click the Europe option
        print("Looking for Europe region button...")

        selectors = [
            (By.CSS_SELECTOR, "button.cmp-languagenavigation__custom-select-btn[rel='Europe']"),
            (By.XPATH, "//button[@rel='Europe' and contains(@class, 'cmp-languagenavigation__custom-select-btn')]"),
            (By.XPATH, "//li[@role='option']//button[@rel='Europe']"),
        ]

        europe_button = None
        for by, selector in selectors:
            try:
                # Wait for dropdown to be visible
                europe_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((by, selector))
                )
                print(f"✓ Found Europe button using: {selector}")
                break
            except TimeoutException:
                print(f"✗ Selector not found: {selector}")
                continue

        if europe_button:
            # Click the Europe option
            try:
                europe_button.click()
                print("✓ Clicked Europe region button")
            except Exception as e:
                print(f"Regular click failed: {str(e)[:100]}, trying JavaScript click")
                driver.execute_script("arguments[0].click();", europe_button)
                print("✓ Clicked Europe region button via JavaScript")

            # Wait for page to update
            time.sleep(3)

            print(f"\nCurrent URL: {driver.current_url}")
            print(f"Page title: {driver.title}")

            # Verify selection
            try:
                main_button = driver.find_element(By.CSS_SELECTOR, "button.cmp-languagenavigation__custom-select")
                print(f"Region dropdown now shows: '{main_button.text}'")
            except:
                pass

        else:
            print("✗ Could not find Europe button")

        # STEP 2: Select Financial Intermediary in the modal
        print("\n=== STEP 2: Selecting Financial Intermediary ===")
        try:
            # Wait for the modal to appear
            print("Waiting for modal dialog to appear...")
            time.sleep(2)

            # Find the Financial Intermediary radio button
            financial_intermediary = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//label[@for='cmp-languagenavigation__audience-input-financial-intermediary']"))
            )

            # Click the label
            financial_intermediary.click()
            print("✓ Clicked Financial Intermediary")
            time.sleep(1)

            # Now click the Continue button
            print("Looking for Continue button...")
            continue_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Continue')]"))
            )

            continue_button.click()
            print("✓ Clicked Continue button")
            time.sleep(3)

        except Exception as e:
            print(f"✗ Could not complete Financial Intermediary selection: {str(e)[:150]}")

        # STEP 3: Accept Cookies
        print("\n=== STEP 3: Accepting Cookies ===")
        try:
            accept_cookies_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Accept Cookies')]"))
            )

            accept_cookies_button.click()
            print("✓ Accepted cookies")
            time.sleep(2)

        except Exception as e:
            print(f"✗ Could not accept cookies (may already be accepted): {str(e)[:150]}")

        # STEP 4: Click Featured Documents dropdown
        print("\n=== STEP 4: Clicking Featured Documents ===")
        try:
            featured_docs_button = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button.cmp-pdp-hero__dropdown-button-download"))
            )
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", featured_docs_button)
            time.sleep(0.5)

            # Use JavaScript click to avoid interception
            driver.execute_script("arguments[0].click();", featured_docs_button)
            print("✓ Clicked Featured Documents dropdown")
            time.sleep(1)

        except Exception as e:
            print(f"✗ Could not click Featured Documents: {str(e)[:150]}")

        # STEP 5: Click Fact Sheet download link
        print("\n=== STEP 5: Clicking Fact Sheet Download ===")
        try:
            fact_sheet_link = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(@data-file-name, 'Fact Sheet')]"))
            )

            # Get the href for logging
            fact_sheet_url = fact_sheet_link.get_attribute('href')
            print(f"Fact Sheet URL: {fact_sheet_url}")

            fact_sheet_link.click()
            print("✓ Clicked Fact Sheet download link")
            time.sleep(2)

        except Exception as e:
            print(f"✗ Could not click Fact Sheet: {str(e)[:150]}")

        # Add your scraping logic here
        # Example: Extract fund data, performance metrics, etc.

        print("\n=== Navigation Complete ===")
        print("Waiting for file download to complete...")
        time.sleep(5)

        # Check if PDF was downloaded
        import os
        import glob
        download_dir = os.path.dirname(os.path.abspath(__file__))
        pdf_files = glob.glob(os.path.join(download_dir, "*.pdf"))
        if pdf_files:
            print(f"\n✓ Downloaded files found in {download_dir}:")
            for pdf in pdf_files:
                file_size = os.path.getsize(pdf) / 1024  # Size in KB
                print(f"  - {os.path.basename(pdf)} ({file_size:.2f} KB)")
        else:
            print(f"\n✗ No PDF files found in {download_dir}")
        
    except Exception as e:
        print(f"\n❌ Error occurred: {type(e).__name__}")
        print(f"Details: {e}")
        
        import traceback
        print("\nFull traceback:")
        traceback.print_exc()
        
        if driver:
            try:
                print(f"\nCurrent URL when error occurred: {driver.current_url}")
            except:
                pass
        
    finally:
        if driver:
            try:
                driver.quit()
                print("\n✓ Browser closed")
            except Exception as e:
                print(f"Error closing browser: {e}")

if __name__ == "__main__":
    print("=" * 70)
    print("Lazard Asset Management Scraper")
    print("=" * 70)
    print(f"Python version: {sys.version}")
    print(f"Platform: {sys.platform}")
    print("=" * 70 + "\n")
    
    scrape_lazard_data()
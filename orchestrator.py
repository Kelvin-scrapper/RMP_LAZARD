import sys
import io
import subprocess
import os

# Fix Unicode encoding for Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def main():
    """Main orchestrator function that calls main.py and map1.py sequentially"""
    print("=" * 70)
    print("RMP LAZARD - AUTOMATED ORCHESTRATOR")
    print("=" * 70)
    print(f"Python version: {sys.version}")
    print(f"Platform: {sys.platform}")
    print("=" * 70)

    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Step 1: Run main.py (Download PDF)
    print("\n" + "=" * 70)
    print("STEP 1: RUNNING main.py - PDF DOWNLOAD")
    print("=" * 70)

    main_script = os.path.join(script_dir, "main.py")
    result1 = subprocess.run([sys.executable, main_script], cwd=script_dir)

    if result1.returncode != 0:
        print("\n❌ FAILED: main.py returned error code", result1.returncode)
        return

    # Step 2: Run map1.py (Extract and Map Data)
    print("\n" + "=" * 70)
    print("STEP 2: RUNNING map1.py - DATA EXTRACTION & MAPPING")
    print("=" * 70)

    map_script = os.path.join(script_dir, "map1.py")
    result2 = subprocess.run([sys.executable, map_script], cwd=script_dir)

    if result2.returncode != 0:
        print("\n❌ FAILED: map1.py returned error code", result2.returncode)
        return

    print("\n" + "=" * 70)
    print("✓ ORCHESTRATOR COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ An unexpected error occurred: {type(e).__name__}")
        print(f"   Details: {e}")
        import traceback
        traceback.print_exc()

#!/usr/bin/env python3
"""
generate_otps.py

Generate random 4-digit numeric passwords where the first digit is not 0,
ensure uniqueness, and save to an .xlsx file.

Usage examples:
  python generate_otps.py --count 100 --output otps.xlsx
  python generate_otps.py -c 9000 -o all_otps.xlsx
"""

import argparse
import random
import sys

try:
    import pandas as pd
except Exception as e:
    print("Error: pandas is required to run this script. Install with: pip install pandas openpyxl")
    raise

def generate_unique_otps(count: int):
    """Generate `count` unique 4-digit OTPS where first digit != 0."""
    MIN = 1000
    MAX_EXCLUSIVE = 10000  # range end (exclusive)
    TOTAL_AVAILABLE = MAX_EXCLUSIVE - MIN  # 9000

    if count < 1:
        raise ValueError("Count must be >= 1.")
    if count > TOTAL_AVAILABLE:
        raise ValueError(f"Requested count ({count}) exceeds available unique OTPs ({TOTAL_AVAILABLE}).")

    # Use random.sample to get unique values without replacement
    nums = random.sample(range(MIN, MAX_EXCLUSIVE), k=count)
    # Format to 4-digit strings (zfill keeps consistent formatting)
    otps = [str(n).zfill(4) for n in nums]
    return otps

def save_to_excel(otps, output_path: str):
    """Save list of OTP strings to an XLSX file using pandas."""
    df = pd.DataFrame({"OTP": otps})
    # Save using openpyxl engine (pandas will use it if installed)
    df.to_excel(output_path, index=False)
    return output_path

def parse_args():
    p = argparse.ArgumentParser(description="Generate unique random 4-digit OTPs (first digit != 0) and save to XLSX.")
    p.add_argument("-c", "--count", type=int, required=True, help="Jumlah password yang mau digenerate (1..9000)")
    p.add_argument("-o", "--output", type=str, default="otp_4digit.xlsx", help="Nama file output .xlsx (default: otp_4digit.xlsx)")
    return p.parse_args()

def main():
    args = parse_args()
    try:
        otps = generate_unique_otps(args.count)
    except ValueError as ve:
        print("Error:", ve)
        sys.exit(1)

    out = save_to_excel(otps, args.output)
    print(f"Berhasil generate {len(otps)} OTP unik. File tersimpan: {out}")

if __name__ == "__main__":
    main()

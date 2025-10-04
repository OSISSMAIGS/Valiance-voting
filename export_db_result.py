#!/usr/bin/env python3
"""
Export semua tabel dari sebuah MySQL database menjadi CSV terpisah.
Konfigurasi koneksi diambil dari file .env:
  DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, (opsional) DB_PORT
Skrip tidak mengubah data database (hanya SELECT).
"""

import argparse
import base64
import csv
import decimal
import datetime
import os
import re
from pathlib import Path
import sys

from dotenv import load_dotenv
import mysql.connector

# load .env dari working directory / file terdekat
load_dotenv()  # akan memuat .env jika ada di CWD

def get_env_or_exit(name: str, default=None):
    val = os.getenv(name, default)
    if val is None:
        print(f"ERROR: variable environment '{name}' tidak ditemukan. Tambahkan ke .env atau export environment.")
        sys.exit(1)
    return val

def serialize_value(val):
    """Konversi value menjadi string aman untuk CSV."""
    if val is None:
        return ""
    if isinstance(val, (bytes, bytearray)):
        # encode binary ke base64 agar tetap text dalam CSV
        return base64.b64encode(val).decode("ascii")
    if isinstance(val, (datetime.datetime, datetime.date, datetime.time)):
        return val.isoformat()
    if isinstance(val, decimal.Decimal):
        return str(val)
    return str(val)


def safe_filename(name: str) -> str:
    """Buat nama file aman dari nama tabel."""
    return re.sub(r"[^\w\-\.]", "_", name)


def export_table_to_csv(conn, db_name: str, table_name: str, out_dir: Path, chunk_size: int = 1000):
    cursor = conn.cursor(dictionary=True)
    query = f"SELECT * FROM `{db_name}`.`{table_name}`"
    cursor.execute(query)

    columns = cursor.column_names  # tuple
    out_path = out_dir / f"{safe_filename(table_name)}.csv"
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(columns)

        while True:
            rows = cursor.fetchmany(chunk_size)
            if not rows:
                break
            for row in rows:
                row_values = [serialize_value(row[col]) for col in columns]
                writer.writerow(row_values)
    cursor.close()
    print(f"✔ Exported table `{table_name}` → {out_path}")


def list_tables(conn, db_name: str):
    cur = conn.cursor()
    cur.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = %s", (db_name,))
    tables = [r[0] for r in cur.fetchall()]
    cur.close()
    return tables


def main():
    parser = argparse.ArgumentParser(description="Export semua tabel MySQL ke CSV (konfigurasi dari .env).")
    parser.add_argument("--out", default="mysql_exports", help="Folder output untuk CSV")
    parser.add_argument("--chunk", type=int, default=1000, help="Jumlah baris per fetch (fetchmany)")
    parser.add_argument("--env-file", default=None, help="Path ke file .env (opsional, default: otomatis load .env di CWD)")
    args = parser.parse_args()

    # jika user mau memuat .env khusus
    if args.env_file:
        env_path = Path(args.env_file)
        if not env_path.exists():
            print(f"ERROR: .env file '{env_path}' tidak ditemukan.")
            sys.exit(1)
        load_dotenv(dotenv_path=str(env_path))

    # Baca konfigurasi dari environment
    host = get_env_or_exit("DB_HOST", "localhost")
    user = get_env_or_exit("DB_USER", "root")
    password = os.getenv("DB_PASSWORD", "")  # password boleh kosong
    db_name = get_env_or_exit("DB_NAME")
    port = int(os.getenv("DB_PORT", "3306"))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Terhubung ke database: host={host}, user={user}, db={db_name}, port={port}")
    conn = mysql.connector.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=db_name,
        charset="utf8mb4",
        use_unicode=True,
    )

    try:
        tables = list_tables(conn, db_name)
        if not tables:
            print("Database tidak memiliki tabel atau nama database salah.")
            return
        print(f"Ditemukan {len(tables)} tabel pada database `{db_name}`. Mulai export...")
        for tbl in tables:
            export_table_to_csv(conn, db_name, tbl, out_dir, chunk_size=args.chunk)
        print("Selesai. Semua tabel telah diexport.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

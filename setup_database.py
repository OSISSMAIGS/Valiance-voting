import mysql.connector
import pandas as pd

# --- KONFIGURASI DATABASE ---
# Ganti dengan konfigurasi MySQL Anda
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '' # Ganti dengan password Anda
}
DB_NAME = 'osis_voting_db'
# ---------------------------


def create_database():
    """Membuat database jika belum ada."""
    try:
        cnx = mysql.connector.connect(**DB_CONFIG)
        cursor = cnx.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print(f"Database '{DB_NAME}' berhasil dibuat atau sudah ada.")
        cursor.close()
        cnx.close()
    except mysql.connector.Error as err:
        print(f"Error saat membuat database: {err}")
        exit(1)

def create_tables():
    """Membuat tabel 'students' dan 'candidates'."""
    try:
        cnx = mysql.connector.connect(**DB_CONFIG, database=DB_NAME)
        cursor = cnx.cursor()

        # Tabel untuk menyimpan data siswa
        create_students_table = """
        CREATE TABLE IF NOT EXISTS students (
            id INT AUTO_INCREMENT PRIMARY KEY,
            Name VARCHAR(255) NOT NULL,
            NIS VARCHAR(20) NOT NULL UNIQUE,
            Email_Address VARCHAR(255) NOT NULL UNIQUE,
            Class VARCHAR(10),
            Password VARCHAR(10) NOT NULL,
            isVote BOOLEAN DEFAULT FALSE,
            Voted_candidate INT DEFAULT NULL
        ) ENGINE=InnoDB;
        """

        # Tabel untuk menyimpan data kandidat dan jumlah suara
        create_candidates_table = """
        CREATE TABLE IF NOT EXISTS candidates (
            id INT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            votes INT DEFAULT 0
        ) ENGINE=InnoDB;
        """
        
        cursor.execute(create_students_table)
        print("Tabel 'students' berhasil dibuat atau sudah ada.")
        
        cursor.execute(create_candidates_table)
        print("Tabel 'candidates' berhasil dibuat atau sudah ada.")

        cursor.close()
        cnx.close()
    except mysql.connector.Error as err:
        print(f"Error saat membuat tabel: {err}")
        exit(1)

def format_nis(nis_value):
    """
    Memformat NIS menjadi format XX.XXXX (4 digit di belakang titik).
    Contoh: 23.17 -> 23.1700, 24.173 -> 24.1730
    """
    # Konversi ke string terlebih dahulu
    nis_str = str(nis_value).strip()
    
    # Jika ada titik, pisahkan bagian depan dan belakang
    if '.' in nis_str:
        parts = nis_str.split('.')
        prefix = parts[0]
        suffix = parts[1] if len(parts) > 1 else ''
        
        # Pastikan suffix memiliki 4 digit dengan menambahkan '0' di belakang
        suffix = suffix.ljust(4, '0')[:4]  # ljust menambahkan '0' di kanan, [:4] membatasi max 4 digit
        
        return f"{prefix}.{suffix}"
    else:
        # Jika tidak ada titik, tambahkan .0000
        return f"{nis_str}.0000"

def import_csv_to_db(csv_file):
    """Membaca file CSV dan memasukkan data ke tabel 'students'."""
    try:
        # Baca CSV dengan keep_default_na=False untuk menghindari konversi string kosong ke NaN
        df = pd.read_csv(csv_file, keep_default_na=False)
        
        # Ganti nama kolom agar sesuai dengan skema database
        df.columns = ['Name', 'NIS', 'Email_Address', 'Class', 'Password']
        
        # Hapus baris yang memiliki nilai kosong pada kolom penting
        df = df[df['Name'].astype(str).str.strip() != '']
        df = df[df['NIS'].astype(str).str.strip() != '']
        df = df[df['Email_Address'].astype(str).str.strip() != '']
        df = df[df['Password'].astype(str).str.strip() != '']
        
        # Replace NaN atau nilai kosong dengan string kosong untuk kolom Class
        df['Class'] = df['Class'].astype(str).replace('nan', '').replace('', 'N/A')
        
        # Format kolom NIS
        df['NIS'] = df['NIS'].apply(format_nis)
        
        # Konversi semua kolom ke string untuk memastikan tidak ada NaN
        df = df.astype(str)
        
        cnx = mysql.connector.connect(**DB_CONFIG, database=DB_NAME)
        cursor = cnx.cursor()

        # Kosongkan tabel sebelum import untuk menghindari duplikasi
        cursor.execute("TRUNCATE TABLE students")
        
        success_count = 0
        for idx, row in df.iterrows():
            try:
                insert_query = """
                INSERT INTO students (Name, NIS, Email_Address, Class, Password)
                VALUES (%s, %s, %s, %s, %s)
                """
                cursor.execute(insert_query, (
                    row['Name'].strip(),
                    row['NIS'].strip(),
                    row['Email_Address'].strip(),
                    row['Class'].strip(),
                    row['Password'].strip()
                ))
                success_count += 1
            except mysql.connector.Error as err:
                print(f"Error pada baris {idx + 2}: {err}")
                print(f"Data: {row.to_dict()}")
        
        cnx.commit()
        print(f"Berhasil mengimpor {success_count} data siswa dari '{csv_file}'.")
        print(f"Contoh NIS yang diformat: {df['NIS'].head().tolist()}")
        
        cursor.close()
        cnx.close()
    except FileNotFoundError:
        print(f"Error: File '{csv_file}' tidak ditemukan.")
        exit(1)
    except mysql.connector.Error as err:
        print(f"Error saat import CSV: {err}")
        exit(1)
    except Exception as e:
        print(f"Terjadi kesalahan: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
        
def populate_candidates():
    """Memasukkan data awal kandidat."""
    candidates_data = [
        (1, 'Sydney Venecia', 0),
        (2, 'Jessica Duangmun', 15),
        (3, 'Rakha Aqila Astro', 0)
    ]
    try:
        cnx = mysql.connector.connect(**DB_CONFIG, database=DB_NAME)
        cursor = cnx.cursor()
        
        # Kosongkan tabel sebelum insert untuk reset
        cursor.execute("TRUNCATE TABLE candidates")

        insert_query = "INSERT INTO candidates (id, name, votes) VALUES (%s, %s, %s)"
        cursor.executemany(insert_query, candidates_data)
        
        cnx.commit()
        print("Data kandidat awal berhasil dimasukkan.")
        cursor.close()
        cnx.close()
    except mysql.connector.Error as err:
        print(f"Error saat memasukkan data kandidat: {err}")
        exit(1)

if __name__ == "__main__":
    create_database()
    create_tables()
    # Pastikan nama file CSV sesuai
    import_csv_to_db('./raw_data/data_pemilu_unfix.csv')
    populate_candidates()
    print("\nSetup database selesai!")
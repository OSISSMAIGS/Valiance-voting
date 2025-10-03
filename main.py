from flask import Flask, render_template, request, jsonify, redirect, url_for
import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'osis_voting_db')
}

# Mapping kandidat ke gambar (hardcoded karena tidak ada di database)
CANDIDATE_IMAGES = {
    1: '../static/img/sydney.png',
    2: '../static/img/jesmun.png',
    3: '../static/img/rakha.png'
}


def get_db_connection():
    """Fungsi untuk menghubungkan ke database."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None


@app.route('/')
def index():
    return render_template('thankyou.html')

@app.route("/sydney")
def sydney():
    return render_template("sydney.html")
@app.route("/jessica")
def jessica():
    return render_template("jessica.html")
@app.route("/rakha")
def rakha():
    return render_template("rakha.html")


@app.route('/success')
def success():
    return render_template('success.html')


@app.route('/result')
def result():
    """Halaman untuk menampilkan hasil voting real-time."""
    return render_template('thankyou.html')

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html")


@app.route('/api/results', methods=['GET'])
def get_results():
    """API endpoint untuk mengambil data hasil voting."""
    conn = get_db_connection()
    if not conn:
        return jsonify({
            'status': 'error',
            'message': 'Koneksi database gagal.'
        }), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        # Ambil data semua kandidat dengan vote count
        cursor.execute("""
            SELECT 
                id,
                name,
                votes
            FROM candidates
            ORDER BY id ASC
        """)
        candidates = cursor.fetchall()
        
        # Hitung total votes
        cursor.execute("SELECT SUM(votes) as total FROM candidates")
        total_result = cursor.fetchone()
        total_votes = total_result['total'] if total_result['total'] else 0
        
        cursor.close()
        conn.close()
        
        # Format data untuk response dengan mapping gambar
        candidates_data = []
        for candidate in candidates:
            candidates_data.append({
                'id': candidate['id'],
                'name': candidate['name'],
                'votes': candidate['votes'],
                'image': url_for('static', filename=CANDIDATE_IMAGES.get(candidate['id'], 'img/default.png'))
            })
        
        return jsonify({
            'status': 'success',
            'candidates': candidates_data,
            'total_votes': total_votes
        })
    
    except mysql.connector.Error as err:
        print(f"Database query error: {err}")
        if conn:
            conn.close()
        return jsonify({
            'status': 'error',
            'message': 'Gagal mengambil data hasil voting.'
        }), 500


@app.route('/search-names', methods=['GET'])
def search_names():
    """API untuk mencari nama siswa berdasarkan query (autocomplete)."""
    query = request.args.get('q', '').strip()
    
    if len(query) < 2:
        return jsonify({'status': 'success', 'names': []})
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'status': 'error', 'message': 'Koneksi database gagal.'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        # Pencarian fleksibel - bisa match di bagian manapun dari nama
        search_pattern = f"%{query}%"
        cursor.execute(
            "SELECT Name FROM students WHERE Name LIKE %s ORDER BY Name LIMIT 5",
            (search_pattern,)
        )
        results = cursor.fetchall()
        names = [row['Name'] for row in results]
        
        cursor.close()
        conn.close()
        
        return jsonify({'status': 'success', 'names': names})
    
    except mysql.connector.Error as err:
        print(f"Database query error: {err}")
        if conn:
            conn.close()
        return jsonify({'status': 'error', 'message': 'Gagal mencari nama.'}), 500


@app.route('/vote', methods=['POST'])
def vote():
    """API untuk memvalidasi pemilih dan menyimpan suara."""
    data = request.get_json()
    name = data.get('name')
    nis = data.get('nis')
    candidate_id = data.get('candidate_id')

    if not all([name, nis, candidate_id]):
        return jsonify({'status': 'error', 'message': 'Data tidak lengkap.'}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({'status': 'error', 'message': 'Koneksi database gagal.'}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM students WHERE Name = %s AND NIS = %s", (name, nis))
    student = cursor.fetchone()
    
    if not student:
        cursor.close()
        conn.close()
        return jsonify({'status': 'error', 'message': 'Nama atau NIS tidak ditemukan.'}), 404

    if student['isVote']:
        cursor.close()
        conn.close()
        return jsonify({'status': 'error', 'message': 'Anda sudah memberikan suara sebelumnya.'}), 403

    # Simpan vote
    try:
        cursor.execute(
            "UPDATE students SET isVote = TRUE, Voted_candidate = %s WHERE NIS = %s",
            (candidate_id, nis)
        )
        cursor.execute(
            "UPDATE candidates SET votes = votes + 1 WHERE id = %s",
            (candidate_id,)
        )
        conn.commit()
        
        cursor.close()
        conn.close()
        return jsonify({'status': 'success', 'message': 'Terima kasih! Suara Anda telah dicatat.'})

    except mysql.connector.Error as err:
        conn.rollback()
        cursor.close()
        conn.close()
        print(f"Database transaction error: {err}")
        return jsonify({'status': 'error', 'message': 'Terjadi kesalahan saat menyimpan suara.'}), 500


if __name__ == '__main__':
    app.run(debug=True)
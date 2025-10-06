"""
File utilitas untuk menangani koneksi ke database PostgreSQL.
"""
import psycopg2
import psycopg2.extras 
import os

def get_db_connection():
    """
    Membuat dan mengembalikan koneksi ke database PostgreSQL.
    Koneksi ini akan mengembalikan baris sebagai dictionary.
    """
    try:
        conn = psycopg2.connect(
            host="localhost",
            port="5432",
            dbname="postgres",
            user="postgres",
            password="postgres" 
        )
        return conn
    except psycopg2.OperationalError as e:
        print(f"Error: Tidak dapat terhubung ke database: {e}")
        raise e

def init_db():
    """
    Fungsi untuk menginisialisasi database dan membuat tabel jika belum ada.
    """
    conn = get_db_connection()
    cur = conn.cursor()
    create_table_query = """
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        email VARCHAR(100) NOT NULL UNIQUE,
        username VARCHAR(50) NOT NULL UNIQUE,
        password_hash VARCHAR(200) NOT NULL,
        role VARCHAR(10) NOT NULL CHECK (role IN ('admin', 'private', 'public')),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );
    """
    
    try:
        cur.execute(create_table_query)
        conn.commit()
        print("Tabel 'users' berhasil diperiksa/dibuat.")
    except psycopg2.Error as e:
        print(f"Gagal membuat tabel 'users': {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()

if __name__ == '__main__':
    init_db()


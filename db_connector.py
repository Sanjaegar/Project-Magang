import psycopg2
import pandas as pd
import sys

def get_data_from_postgres():
    """
    Fungsi untuk terhubung ke database PostgreSQL lokal dan mengambil data
    dari sebuah tabel, lalu menampilkannya sebagai DataFrame pandas.
    """
    try:
        conn = psycopg2.connect(
            host="localhost",       
            port="5432",            
            dbname="postgres",      
            user="postgres",        
            password="postgres" 
        )

        query = "SELECT * FROM public.laporan_crm;"

        print(f"Menjalankan query: {query}")

        df = pd.read_sql(query, conn)

        print("\n=== Data berhasil diambil: ===")
        print(df)

    except psycopg2.OperationalError as e:
        print(f"Error: Tidak dapat terhubung ke database.", file=sys.stderr)
        print(f"Detail: {e}", file=sys.stderr)
        print("\nPastikan:", file=sys.stderr)
        print("1. Server PostgreSQL Anda sedang berjalan.", file=sys.stderr)
        print("2. 'host', 'dbname', 'user', dan 'password' sudah benar.", file=sys.stderr)
    
    except pd.io.sql.DatabaseError as e:
        print(f"Error saat menjalankan query SQL.", file=sys.stderr)
        print(f"Detail: {e}", file=sys.stderr)
        print("\nPastikan nama tabel 'public.laporan_crm' sudah benar dan ada di database.", file=sys.stderr)

    except Exception as e:
        print(f"Terjadi error yang tidak terduga: {e}", file=sys.stderr)

    finally:
        if 'conn' in locals() and conn is not None:
            conn.close()
            print("\nKoneksi ke database telah ditutup.")

if __name__ == "__main__":
    get_data_from_postgres()


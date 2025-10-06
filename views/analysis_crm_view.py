import os
import google.generativeai as genai
from flask import Blueprint, render_template, request, jsonify, session
import psycopg2
import pandas as pd
from psycopg2.extras import DictCursor
import re
from .home_view import login_required

try:
    API_KEY = os.environ.get("GEMINI_API_KEY", "AIzaSyCtLYS8Qac1masAvI30ryBYk5r-WTQJSvE")
    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash')
except Exception as e:
    print(f"Error konfigurasi AI: {e}")
    model = None

analysis_crm_bp = Blueprint('analysis_crm', __name__)
DB_CONFIG = {
    "host": "localhost",
    "port": "5432",
    "dbname": "postgres",
    "user": "postgres",
    "password": "postgres"
}
TARGET_TABLE = "public.laporan_crm"
DATE_FILTER_COLUMN = "waktu_laporan_dibuat"


def get_db_connection():
    """Membuka koneksi baru ke database PostgreSQL."""
    conn = psycopg2.connect(**DB_CONFIG)
    return conn

@analysis_crm_bp.route('/analysis_crm')
@login_required
def analysis_crm_home():
    """
    Route untuk halaman utama Analisis Cepat Respon Masyarakat (CRM).
    Memuat state sebelumnya dari session jika ada, atau memulai sesi baru jika diminta.
    """
    is_new_session = request.args.get('new', 'false').lower() == 'true'
    
    if is_new_session:
        session.pop('crm_topic', None)
        session.pop('crm_keywords', None)
        session.pop('crm_start_date', None)
        session.pop('crm_end_date', None)
        session.pop('crm_report_data', None)
    initial_state = {
        "topic": session.get('crm_topic'),
        "keywords": session.get('crm_keywords'),
        "startDate": session.get('crm_start_date'),
        "endDate": session.get('crm_end_date'),
        "reportData": session.get('crm_report_data')
    }
    return render_template('analysis_crm.html', active_page='analysis_crm', initial_state=initial_state)

@analysis_crm_bp.route('/generate_keywords', methods=['POST'])
@login_required 
def generate_keywords_endpoint():
    """
    Endpoint API untuk menghasilkan keywords berdasarkan topik dari frontend.
    """
    if not model:
        return jsonify({'error': 'Model AI tidak berhasil dikonfigurasi. Periksa API Key di environment variable dan log server.'}), 500
    data = request.get_json()
    topic = data.get('topic')
    if not topic:
        return jsonify({'error': 'Topik tidak boleh kosong.'}), 400
    try:
        session['crm_topic'] = topic
        
        prompt = f"""
        Buatkan maksimal 20 keyword yang paling relevan untuk menganalisis topik "{topic}" di Jakarta.
        Jawab HANYA dengan daftar keyword yang dipisahkan koma, tanpa kalimat pembuka atau penutup.
        Contoh: kemacetan, lalu lintas, macet, jakarta.
        Pastikan setiap keyword sudah bersih (tidak perlu trim atau lowercase).
        """
        response = model.generate_content(prompt)
        keywords_text = response.text.strip()
        return jsonify({'keywords': keywords_text})
    except Exception as e:
        error_details = str(e)
        print(f"Error saat menghubungi API AI: {error_details}")
        return jsonify({'error': f'Gagal menghubungi API AI. Detail: {error_details}'}), 500

@analysis_crm_bp.route('/fetch_reports', methods=['POST'])
@login_required 
def fetch_reports_endpoint():
    """
    Endpoint untuk mengambil data laporan dari database dan menyorot kata kunci.
    """
    data = request.get_json()
    keywords = data.get('keywords', [])
    start_date = data.get('startDate')
    end_date = data.get('endDate')

    if not all([keywords, start_date, end_date]):
        return jsonify({"error": "Parameter tidak lengkap."}), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        schema_name, table_name = TARGET_TABLE.split('.')
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position;
        """, (schema_name, table_name))
        all_columns = [row[0] for row in cursor.fetchall()]
        select_parts = []
        for col in all_columns:
            if 'waktu' in col:
                select_parts.append(f"to_char({col}, 'DD-MM-YYYY HH24:MI') AS {col}")
            else:
                select_parts.append(col)
        select_clause = ", ".join(select_parts)
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            AND data_type IN ('text', 'character varying', 'varchar');
        """, (schema_name, table_name))
        searchable_columns = [row[0] for row in cursor.fetchall()]
        
        if not searchable_columns:
             return jsonify({"error": f"Tidak ditemukan kolom teks untuk pencarian di tabel {TARGET_TABLE}."}), 400
        query_parts = []
        params = []
        for keyword in keywords:
            per_keyword_parts = [f"{col} ILIKE %s" for col in searchable_columns]
            query_parts.append(f"({ ' OR '.join(per_keyword_parts) })")
            params.extend([f'%{keyword}%'] * len(searchable_columns))
        
        keyword_query_string = " OR ".join(query_parts)
        base_query = f"""
            SELECT {select_clause}
            FROM {TARGET_TABLE}
            WHERE {DATE_FILTER_COLUMN}::date BETWEEN %s AND %s
            AND ({keyword_query_string});
        """

        final_params = [start_date, end_date] + params

        df = pd.read_sql(base_query, conn, params=final_params)
        df = df.fillna('')
        for col in df.select_dtypes(include=['object']).columns:
            for keyword in keywords:
                def highlight_match(match):
                    return f'<mark>{match.group(0)}</mark>'
                pattern = re.compile(re.escape(keyword), re.IGNORECASE)
                df[col] = df[col].astype(str).apply(lambda x: pattern.sub(highlight_match, x))
        report_data = df.to_dict(orient='records')
        session['crm_report_data'] = report_data
        session['crm_keywords'] = keywords
        session['crm_start_date'] = start_date
        session['crm_end_date'] = end_date

        return jsonify(report_data)

    except psycopg2.Error as e:
        print(f"Database query error: {e}")
        error_message = f"Terjadi kesalahan pada database. Detail: {e.pgerror}"
        return jsonify({"error": error_message}), 500
    except Exception as e:
        print(f"An error occurred: {e}")
        return jsonify({"error": f"Terjadi kesalahan di server: {e}"}), 500
    finally:
        if conn:
            conn.close()

@analysis_crm_bp.route('/delete_report_data', methods=['POST'])
@login_required 
def delete_report_data():
    """
    Menghapus baris atau kolom dari data laporan dan memperbarui session.
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request tidak valid.'}), 400

    rows_to_delete = data.get('rows', [])
    cols_to_delete = data.get('cols', [])
    report_data = data.get('report_data', [])

    if not report_data:
        return jsonify([])

    df = pd.DataFrame(report_data)

    if not df.empty:
        if rows_to_delete:
            try:
                rows_to_delete_indices = [int(i) for i in rows_to_delete]
                valid_indices_to_drop = [i for i in rows_to_delete_indices if i in df.index]

                if valid_indices_to_drop:
                    df.drop(index=valid_indices_to_drop, inplace=True)
            
            except (ValueError, TypeError) as e:
                print(f"Error converting row indices: {e}")
                return jsonify({'error': 'Indeks baris yang diberikan tidak valid.'}), 400

        if cols_to_delete:
            df.drop(columns=cols_to_delete, inplace=True, errors='ignore')

    df.reset_index(drop=True, inplace=True)

    updated_data = df.to_dict(orient='records')
    session['crm_report_data'] = updated_data
    
    return jsonify(updated_data)


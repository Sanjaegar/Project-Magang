import os
import re
import uuid
import pandas as pd
import io
from collections import defaultdict
from flask import (Blueprint, request, session, render_template, redirect, 
                   url_for, current_app, send_file, jsonify)
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
from .home_view import login_required

ALLOWED_EXTENSIONS = {'csv', 'xls', 'xlsx'}

def allowed_file(filename):
    """Mengecek apakah ekstensi file diizinkan."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def read_dataframe(filepath, delimiter=','):
    """Membaca dataframe dari file, mendukung CSV dengan delimiter kustom dan Excel."""
    if filepath.endswith('.csv'):
        try:
            return pd.read_csv(filepath, low_memory=False, sep=delimiter)
        except Exception:
            return pd.read_csv(filepath, low_memory=False, sep=None, engine='python')
    else:
        return pd.read_excel(filepath)

def save_dataframe(df, filepath):
    """Menyimpan dataframe ke file CSV."""
    df.to_csv(filepath, index=False)

detector_bp = Blueprint('detector', __name__)

def clear_tool_session():
    """Menghapus kunci sesi yang terkait dengan alat detektor/pembersih dengan aman."""
    session.pop('filepath', None)
    session.pop('raw_filepath', None)
    session.pop('original_filename', None)
    session.pop('sheet_names', None)
    session.pop('selected_sheet', None)
    session.pop('delimiter', None)
    session.pop('col_types', None)

def _clean_and_parse_date(date_string):
    """Helper function to parse various date formats, including Indonesian months."""
    if pd.isna(date_string):
        return pd.NaT
    
    s = str(date_string).lower().strip()
    month_map = {
        'januari': 'january', 'februari': 'february', 'maret': 'march', 'april': 'april',
        'mei': 'may', 'juni': 'june', 'juli': 'july', 'agustus': 'august',
        'september': 'september', 'oktober': 'october', 'november': 'november', 'desember': 'december',
        'jan': 'jan', 'feb': 'feb', 'mar': 'mar', 'apr': 'apr', 'mei': 'may', 'jun': 'jun',
        'jul': 'jul', 'agu': 'aug', 'sep': 'sep', 'okt': 'oct', 'nov': 'nov', 'des': 'dec'
    }
    for id_month, en_month in month_map.items():
        s = s.replace(id_month, en_month)
    s = re.sub(r'[^\d\w\s/.-:]', '', s)
    return pd.to_datetime(s, dayfirst=True, errors='coerce')


def detect_all_issues(df, col_types):
    """Mendeteksi semua masalah dan mengembalikan struktur data untuk log interaktif."""
    issues = {'missing': [], 'duplicates': [], 'symbols': [], 'contaminated_alpha': [], 'contaminated_numeric': [], 'unstandardized': []}
    
    symbol_pattern = re.compile(r'[!@#$%^&*()_+<>?:"/\\~`{}\[\]|;\'\.]')
    missing_markers = ['-', 'null', '0', 'kosong', 'na', 'nan', 'none', '']
    
    missing_locations, symbol_locations, contaminated_alpha_locations, contaminated_numeric_locations, unstandardized_locations = [], [], [], [], []
    capitalization_columns = []
    issues['duplicates'] = df[df.duplicated(keep=False)].index.tolist()

    for i, col in enumerate(df.columns):
        col_type = col_types.get(str(i))
        if df[col].dtype == 'object':
            col_series = df[col].dropna()
            if not col_series.empty:
                nunique_raw = col_series.nunique()
                nunique_standardized = col_series.str.lower().str.strip().nunique()
                if nunique_raw > nunique_standardized and nunique_raw < len(col_series) * 0.95:
                    capitalization_columns.append(col)

        for j, val in enumerate(df[col]):
            s_val = str(val).strip()
            if pd.isna(val) or s_val.lower() in missing_markers:
                issues['missing'].append(f"{j}-{i}")
                missing_locations.append((j, col))
                continue 
            if col_type == 'numeric' and any(char.isalpha() for char in s_val):
                issues['contaminated_alpha'].append(f"{j}-{i}")
                contaminated_alpha_locations.append((j, col))
            elif col_type == 'alpha' and any(char.isdigit() for char in s_val):
                issues['contaminated_numeric'].append(f"{j}-{i}")
                contaminated_numeric_locations.append((j, col))
            if col_type == 'date':
                try:
                    if pd.to_datetime(s_val, dayfirst=True, errors='coerce') is pd.NaT:
                        issues['unstandardized'].append(f"{j}-{i}")
                        unstandardized_locations.append((j, col))
                except (ValueError, TypeError):
                    issues['unstandardized'].append(f"{j}-{i}")
                    unstandardized_locations.append((j, col))
            elif col_type == 'timestamp':
                try:
                    if pd.to_datetime(s_val, dayfirst=True, errors='coerce') is pd.NaT:
                        issues['unstandardized'].append(f"{j}-{i}")
                        unstandardized_locations.append((j, col))
                except (ValueError, TypeError):
                    issues['unstandardized'].append(f"{j}-{i}")
                    unstandardized_locations.append((j, col))
            if col_type not in ['date', 'timestamp'] and isinstance(val, str) and symbol_pattern.search(val):
                issues['symbols'].append(f"{j}-{i}")
                symbol_locations.append((j, col))


    issue_data_raw = [
        ("Data Duplikat", "duplicates", [(idx, 'N/A') for idx in issues['duplicates']], "bg-green-600 text-white"),
        ("Data Hilang", "missing", missing_locations, "bg-red-600 text-white"),
        ("Terkontaminasi Huruf", "contaminated_alpha", contaminated_alpha_locations, "bg-yellow-500 text-black"),
        ("Terkontaminasi Angka", "contaminated_numeric", contaminated_numeric_locations, "bg-amber-500 text-black"),
        ("Terkontaminasi Simbol", "symbols", symbol_locations, "bg-purple-600 text-white"),
        ("Format Tidak Standar", "unstandardized", unstandardized_locations, "bg-sky-600 text-white"),
        ("Perlu Standardisasi Kapitalisasi", "capitalization", [(col, 'COLUMN_ONLY') for col in capitalization_columns], "bg-indigo-600 text-white")
    ]
    log_data_structured = []
    for name, key, locations, color in issue_data_raw:
        if not locations:
            continue
        
        summary = {}
        if key == 'duplicates':
            duplicated_df = df.loc[df.duplicated(keep=False)]
            if not duplicated_df.empty:
                grouped = duplicated_df.groupby(list(duplicated_df.columns))
                duplicate_groups = [group.index.tolist() for _, group in grouped if len(group) > 1]
                for i, group in enumerate(duplicate_groups):
                    row_numbers = [str(r + 1) for r in sorted(group)]
                    summary_key = f"Grup Duplikat #{i + 1} ({len(row_numbers)} baris)"
                    summary_value = f"Terdeteksi pada baris: {', '.join(row_numbers)}"
                    summary[summary_key] = summary_value
        
        elif key == 'capitalization':
            summary_temp = defaultdict(int)
            for loc in locations:
                summary_temp[loc[0]] = 1 
            summary = dict(sorted(summary_temp.items(), key=lambda item: item[1], reverse=True))

        else: 
            summary_temp = defaultdict(int)
            for _, col_name in locations:
                summary_temp[col_name] += 1
            summary = dict(sorted(summary_temp.items(), key=lambda item: item[1], reverse=True))

        total_unique_items = len(set(locations))

        log_data_structured.append({
            'name': name, 'key': key, 'total': total_unique_items,
            'color_class': color,
            'summary': summary,
            'details': locations, 'modal_id': f'modal-{key}'
        })
        
    return issues, log_data_structured


@detector_bp.route('/', methods=['GET', 'POST'])
@detector_bp.route('/detector', methods=['GET', 'POST'])
@login_required 
def detector():
    context = {
        'headers': [], 'data': [], 'log_data': [],
        'issues': {}, 'data_uploaded': False, 
        'active_page': 'detector', 'col_types': {}, 'rows': 0, 'cols': 0, 
        'issues_found': False, 'error': None
    }
    
    df = None
    action = request.form.get('action')
    issues, log_data = {}, []

    if request.method == 'POST':
        if action == 'upload':
            try:
                file = request.files.get('file')
                
                if file and file.filename:
                    clear_tool_session()
                    filename = secure_filename(file.filename)
                    if not allowed_file(filename):
                        context['error'] = {'title': 'Kesalahan Format File', 'message': "Format file tidak valid. Hanya format CSV, XLS, dan XLSX yang diizinkan."}
                        return render_template('detector.html', **context)
                    
                    raw_filename = f"raw_{uuid.uuid4()}_{filename}"
                    raw_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], raw_filename)
                    file.save(raw_filepath)
                    
                    session['raw_filepath'] = raw_filepath
                    session['original_filename'] = filename
                
                elif 'raw_filepath' not in session:
                    context['error'] = {'title': 'Kesalahan Unggah', 'message': "Silakan pilih file terlebih dahulu."}
                    return render_template('detector.html', **context)

                raw_filepath = session['raw_filepath']
                filename = session['original_filename']
                
                delimiter = request.form.get('delimiter_select')
                if delimiter == 'other':
                    delimiter = request.form.get('delimiter_other', ',')
                session['delimiter'] = delimiter

                if filename.lower().endswith(('.xls', '.xlsx')):
                    xls = pd.ExcelFile(raw_filepath)
                    sheet_names = xls.sheet_names
                    session['sheet_names'] = sheet_names
                    return render_template('detector.html', **context)
                
                df = read_dataframe(raw_filepath, delimiter=delimiter)
                if df is not None and not df.empty:
                    unique_id = str(uuid.uuid4())
                    internal_filename = f"{unique_id}_{filename.rsplit('.', 1)[0]}.csv"
                    internal_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], internal_filename)
                    
                    df = df.apply(lambda x: x.str.strip() if x.dtype == "object" else x)
                    save_dataframe(df, internal_filepath)
                    session['filepath'] = internal_filepath
                else:
                    context['error'] = {'title': 'File Kosong', 'message': "File yang diunggah kosong atau tidak memiliki data yang valid."}

            except RequestEntityTooLarge:
                context['error'] = {'title': 'File Terlalu Besar', 'message': "Ukuran file melebihi batas 10MB."}
            except Exception as e:
                context['error'] = {'title': 'Kesalahan Pemrosesan', 'message': f"Gagal memproses file: {e}"}

        elif action == 'load_sheet':
            raw_filepath = session.get('raw_filepath')
            selected_sheet = request.form.get('sheet_name')
            
            if not raw_filepath or not os.path.exists(raw_filepath):
                clear_tool_session()
                context['error'] = {'title': 'Sesi Berakhir', 'message': 'File asli tidak ditemukan, silakan unggah ulang.'}
                return render_template('detector.html', **context)
            
            if not selected_sheet:
                context['error'] = {'title': 'Kesalahan Memuat Sheet', 'message': "Silakan pilih sheet yang valid."}
                return render_template('detector.html', **context)

            try:
                df = pd.read_excel(raw_filepath, sheet_name=selected_sheet)
                session['selected_sheet'] = selected_sheet

                if df.empty:
                    context['error'] = {'title': 'Sheet Kosong', 'message': f"Sheet '{selected_sheet}' yang Anda pilih tidak berisi data. Silakan pilih sheet lain."}
                    session.pop('filepath', None)
                    return render_template('detector.html', **context)

                unique_id = str(uuid.uuid4())
                internal_filename = f"{unique_id}_{selected_sheet}.csv"
                internal_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], internal_filename)
                
                df = df.apply(lambda x: x.str.strip() if x.dtype == "object" else x)
                save_dataframe(df, internal_filepath)
                
                session['filepath'] = internal_filepath
            except Exception as e:
                context['error'] = {'title': 'Kesalahan Memuat Sheet', 'message': f"Gagal memuat sheet: {e}"}

        elif action == 'find_issues':
            if 'filepath' in session and os.path.exists(session['filepath']):
                df = read_dataframe(session['filepath'])
                col_types = {str(i): request.form.get(f'col_type_{i}', 'any') for i, col in enumerate(df.columns)}
                session['col_types'] = col_types
                issues, log_data = detect_all_issues(df, col_types)
            else:
                context['error'] = {'title': 'Sesi Berakhir', 'message': 'Tidak ada data yang diproses. Silakan unggah file lagi.'}
    
    if df is None and 'filepath' in session and os.path.exists(session['filepath']):
        df = read_dataframe(session['filepath'])

    if df is not None:
        rows, cols = df.shape
        context.update({
            'rows': rows, 'cols': cols, 'headers': df.columns.tolist(), 
            'data': [(row_idx, list(enumerate(row_values))) for row_idx, row_values in enumerate(df.fillna('').values.tolist())],
            'data_uploaded': True
        })
        context['col_types'] = session.get('col_types', {})
        context['issues'] = issues
        context['log_data'] = log_data
        context['issues_found'] = bool(log_data)

    return render_template('detector.html', **context)


@detector_bp.route('/get_unique_values', methods=['POST'])
@login_required 
def get_unique_values():
    """Menangani permintaan AJAX untuk mendapatkan nilai unik."""
    filepath = session.get('filepath')
    if not filepath or not os.path.exists(filepath):
        return jsonify({'error': 'File not found or session expired'}), 404

    try:
        df = read_dataframe(filepath)
    except Exception as e:
        return jsonify({'error': f'Failed to read data file: {e}'}), 500

    grouping_cols = request.json.get('columns', [])
    if not grouping_cols:
        return jsonify({'error': 'No columns selected for grouping'}), 400

    try:
        if not all(col in df.columns for col in grouping_cols):
             return jsonify({'error': 'One or more selected columns not found.'}), 400

        grouped_df = df.groupby(grouping_cols).size().reset_index(name='Count')
        
        sort_order_columns = grouping_cols + ['Count']
        ascending_order = [True] * len(grouping_cols) + [False]
        grouped_df = grouped_df.sort_values(by=sort_order_columns, ascending=ascending_order)
        
        response_data = {
            'headers': grouping_cols + ['Count'],
            'data': grouped_df.values.tolist()
        }
        return jsonify(response_data)
    except Exception as e:
        return jsonify({'error': f'An error occurred during grouping: {e}'}), 500

@detector_bp.route('/download-file', methods=['POST'])
@login_required 
def download_file():
    """Route untuk mengunduh data yang sudah dibersihkan."""
    filepath = session.get('filepath')
    if not filepath or not os.path.exists(filepath):
        return "Error: File tidak ditemukan atau sesi telah berakhir.", 404
    
    df = read_dataframe(filepath)
    file_type = request.form.get('file_type', 'csv')
    filename = request.form.get('filename', 'cleaned_data')
    
    if not filename.lower().endswith(f'.{file_type}'):
        filename += f'.{file_type}'
    
    buffer = io.BytesIO()
    if file_type == 'csv':
        df.to_csv(buffer, index=False)
        mimetype = 'text/csv'
    elif file_type == 'xlsx':
        df.to_excel(buffer, index=False, engine='openpyxl')
        mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    elif file_type == 'json':
        df.to_json(buffer, orient='records', indent=4)
        mimetype = 'application/json'
    elif file_type == 'txt':
        df.to_csv(buffer, index=False, sep='\t')
        mimetype = 'text/plain'
    else:
        return "Error: Tipe file tidak valid.", 400
    
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype=mimetype)


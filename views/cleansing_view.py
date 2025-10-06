import os
import re
import pandas as pd
from collections import defaultdict
from flask import (Blueprint, request, session, render_template, redirect, url_for)
from views.detector_view import read_dataframe, save_dataframe, detect_all_issues, _clean_and_parse_date
from views.home_view import login_required

cleansing_bp = Blueprint('cleansing', __name__)
def clean_date_value(date_str):
    """Membersihkan dan menstandarisasi nilai tanggal."""
    dt = _clean_and_parse_date(date_str)
    if pd.notna(dt):
        return dt.strftime('%Y-%m-%d')
    return str(date_str)

def clean_timestamp_value(ts_str):
    """Membersihkan dan menstandarisasi nilai timestamp."""
    dt = _clean_and_parse_date(ts_str)
    if pd.notna(dt):
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    return str(ts_str)

def remove_symbols(val):
    """Menghapus simbol dari string."""
    if isinstance(val, str):
        return re.sub(r'[!@#$%^&*()_+<>?:"/\\~`{}\[\]|;\'\.]', '', val)
    return val

def clean_column_numerics(val):
    """Menghapus huruf dari string (untuk kolom numerik)."""
    if isinstance(val, str):
        return re.sub(r'[a-zA-Z]', '', val)
    return val

def clean_column_alphas(val):
    """Menghapus angka dari string (untuk kolom alphabet)."""
    if isinstance(val, str):
        return re.sub(r'[0-9]', '', val)
    return val

def clear_tool_session():
    """Menghapus kunci sesi yang terkait dengan alat detektor/pembersih."""
    session.pop('filepath', None)
    session.pop('raw_filepath', None)
    session.pop('original_filename', None)
    session.pop('sheet_names', None)
    session.pop('selected_sheet', None)
    session.pop('delimiter', None)
    session.pop('col_types', None)

@cleansing_bp.route('/cleansing', methods=['GET', 'POST'])
@login_required 
def cleansing_home():
    """Route untuk halaman pembersihan: menampilkan masalah dan menyediakan alat pembersihan."""
    context = {
        'headers': [], 'data': [], 'log_data': [], 'cleaning_log': '',
        'issues': {}, 'data_uploaded': False, 'active_page': 'cleansing',
        'rows': 0, 'cols': 0, 'error': None
    }

    filepath = session.get('filepath')
    if not filepath or not os.path.exists(filepath):
        clear_tool_session() 
        context['error'] = {'title': 'Sesi Berakhir', 'message': 'File tidak ditemukan atau sesi telah berakhir. Silakan mulai lagi dari halaman deteksi.'}
        return redirect(url_for('detector.detector'))

    try:
        df = read_dataframe(filepath)
        context['data_uploaded'] = True
    except Exception as e:
        clear_tool_session() 
        context['error'] = {'title': 'Kesalahan Membaca File', 'message': f"Gagal membaca file dari sesi: {e}"}
        return redirect(url_for('detector.detector'))

    col_types = session.get('col_types', {})

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'clean_selected_rows':
            selected_rows = request.form.getlist('selected_rows')
            if not selected_rows:
                context['error'] = {'title': 'Aksi Gagal', 'message': "Silakan pilih setidaknya satu baris untuk dihapus."}
            else:
                rows_to_delete_indices = [int(i) for i in selected_rows]
                issues_before_delete, _ = detect_all_issues(df, col_types)
                duplicate_indices_before_delete = set(issues_before_delete.get('duplicates', []))

                deleted_duplicates_indices = sorted([i for i in rows_to_delete_indices if i in duplicate_indices_before_delete])
                deleted_other_indices = sorted([i for i in rows_to_delete_indices if i not in duplicate_indices_before_delete])
                df.drop(index=rows_to_delete_indices, inplace=True)

                log_parts = []
                if deleted_duplicates_indices:
                    row_nums = ', '.join(str(i + 1) for i in deleted_duplicates_indices)
                    s = 'baris'
                    log_parts.append(f"{len(deleted_duplicates_indices)} {s} duplikat telah dihapus (baris no. {row_nums})")

                if deleted_other_indices:
                    row_nums = ', '.join(str(i + 1) for i in deleted_other_indices)
                    s = 'baris'
                    log_parts.append(f"{len(deleted_other_indices)} {s} lainnya telah dihapus (baris no. {row_nums})")

                if not log_parts:
                    context['cleaning_log'] = f"Tidak ada baris yang dihapus."
                else:
                    context['cleaning_log'] = f"Berhasil menghapus: {'; '.join(log_parts)}."
        elif action == 'delete_cols':
            cols_to_delete = request.form.getlist('selected_cols')
            if not cols_to_delete:
                context['error'] = {'title': 'Aksi Gagal', 'message': "Silakan pilih setidaknya satu kolom untuk dihapus."}
            else:
                original_columns = df.columns.tolist()
                valid_cols_to_delete = [col for col in cols_to_delete if col in original_columns]
                invalid_cols = [col for col in cols_to_delete if col not in original_columns]

                final_log_message = ""

                if valid_cols_to_delete:
                    df.drop(columns=valid_cols_to_delete, inplace=True)
                    new_columns = df.columns.tolist()
                    old_col_types = session.get('col_types', {})
                    new_col_types = {}
                    for i, col_name in enumerate(new_columns):
                        try:
                            old_idx = original_columns.index(col_name)
                            old_col_type = old_col_types.get(str(old_idx))
                            if old_col_type:
                                new_col_types[str(i)] = old_col_type
                        except ValueError:
                            pass
                    session['col_types'] = new_col_types
                    col_types = new_col_types
                    
                    final_log_message = f"Berhasil menghapus kolom: {', '.join([f'{c}' for c in valid_cols_to_delete])}."

                if invalid_cols:
                    invalid_cols_str = ", ".join([f"'{c}'" for c in invalid_cols])
                    if final_log_message:
                        final_log_message += f" (Catatan: Kolom {invalid_cols_str} tidak ditemukan)."
                    else:
                        final_log_message = f"Tidak ada kolom yang dihapus. Kolom {invalid_cols_str} tidak ditemukan."
                
                context['cleaning_log'] = final_log_message
        elif action == 'manual_standardize':
            column = request.form.get('standardize_column')
            find_val = request.form.get('find_value')
            replace_val = request.form.get('replace_value')
            if not column or find_val is None or replace_val is None:
                context['error'] = {'title': 'Aksi Gagal', 'message': "Silakan isi semua bidang untuk menstandarisasi data."}
            else:
                try:
                    df[column] = df[column].astype(str).replace(find_val, replace_val)
                    context['cleaning_log'] = f"Berhasil mengganti '{find_val}' menjadi '{replace_val}' di kolom '{column}'."
                except Exception as e:
                    context['error'] = {'title': 'Kesalahan Standardisasi', 'message': f"Gagal menstandarisasi data: {e}"}
        elif action == 'auto_clean':
            selected_cols = request.form.getlist('selected_cols')
            if not selected_cols:
                context['error'] = {'title': 'Aksi Gagal', 'message': "Silakan pilih satu atau lebih kolom untuk dibersihkan."}
            else:
                _, log_data_before = detect_all_issues(df, col_types)
                issue_map = defaultdict(set)
                for issue_item in log_data_before:
                    key = issue_item['key']
                    if key in ['contaminated_alpha', 'contaminated_numeric', 'symbols', 'unstandardized']:
                        for col_name in issue_item['summary'].keys():
                            issue_map[col_name].add(key)
                cleaned_cols_log = defaultdict(list)
                for col_name in selected_cols:
                    if col_name in issue_map:
                        issues_in_col = issue_map[col_name]
                        col_idx_str = str(df.columns.get_loc(col_name))
                        column_type = col_types.get(col_idx_str)

                        if column_type == 'date':
                            if 'unstandardized' in issues_in_col:
                                df[col_name] = df[col_name].apply(clean_date_value)
                                cleaned_cols_log[col_name].append("format tanggal")
                        elif column_type == 'timestamp':
                            if 'unstandardized' in issues_in_col:
                                df[col_name] = df[col_name].apply(clean_timestamp_value)
                                cleaned_cols_log[col_name].append("format timestamp")
                        else:
                            if 'contaminated_alpha' in issues_in_col:
                                df[col_name] = df[col_name].apply(clean_column_numerics)
                                cleaned_cols_log[col_name].append("huruf")
                            if 'contaminated_numeric' in issues_in_col:
                                df[col_name] = df[col_name].apply(clean_column_alphas)
                                cleaned_cols_log[col_name].append("angka")
                            if 'symbols' in issues_in_col:
                                df[col_name] = df[col_name].apply(remove_symbols)
                                cleaned_cols_log[col_name].append("simbol")
                
                if cleaned_cols_log:
                    log_messages = [f"'{col}' (dari {', '.join(types)})" for col, types in cleaned_cols_log.items()]
                    context['cleaning_log'] = f"Auto Clean Berhasil: Membersihkan masalah pada kolom: {', '.join(log_messages)}."
                else:
                    context['cleaning_log'] = "Auto Clean: Tidak ada masalah yang bisa dibersihkan secara otomatis pada kolom yang dipilih."
            
        save_dataframe(df, filepath)
    
    issues, log_data = detect_all_issues(df, col_types)

    rows, cols = df.shape
    context.update({
        'rows': rows, 'cols': cols, 'headers': df.columns.tolist(),
        'data': [(idx, list(enumerate(vals))) for idx, vals in enumerate(df.fillna('').values.tolist())],
        'issues': issues,
        'log_data': log_data,
        'issues_found': bool(log_data)
    })

    return render_template('cleansing.html', **context)




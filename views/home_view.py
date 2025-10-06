from flask import Blueprint, render_template, session, redirect, url_for, flash
from functools import wraps

home_bp = Blueprint('home', __name__)
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Anda harus login untuk mengakses halaman ini.", "error")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function
def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session or session['role'] not in allowed_roles:
                flash("Anda tidak memiliki izin untuk mengakses halaman ini.", "error")
                return redirect(url_for('home.landing_page'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@home_bp.route('/')
def index():
    """
    Route untuk URL root. Jika sudah login, arahkan ke home. Jika belum, ke halaman login.
    """
    if 'user_id' in session:
        return redirect(url_for('home.landing_page'))
    return redirect(url_for('auth.login'))


@home_bp.route('/home')
@login_required
def landing_page():
    """
    Route untuk halaman beranda yang berisi menu utama.
    Tampilan tombol disesuaikan berdasarkan role pengguna.
    """
    user_role = session.get('role')

    buttons = []
    if user_role in ['admin', 'private']:
        buttons.append({'text': 'Analysis', 'url': 'home.analysis_menu', 'color': 'bg-teal-600', 'hover': 'hover:bg-teal-700'})
    
    if user_role in ['admin', 'private', 'public']:
        buttons.append({'text': 'Online Advance Cleansing', 'url': 'home.online_cleansing_menu', 'color': 'bg-blue-600', 'hover': 'hover:bg-blue-700'})
        buttons.append({'text': 'Portal API', 'url': '#', 'color': 'bg-gray-700', 'hover': 'hover:bg-gray-800', 'disabled': True, 'tooltip': 'Coming Soon'})

    return render_template('landing.html', 
                           title="Jakarta Smart City", 
                           subtitle="ADVANCED DATA CLEANING TOOLS & CRM ANALYSIS REPORT", 
                           buttons=buttons)

@home_bp.route('/online-cleansing')
@login_required
@role_required(['admin', 'private', 'public'])
def online_cleansing_menu():
    """
    Route untuk sub-menu Online Advance Cleansing.
    """
    cleansing_submenu = [
        {'text': 'Data Detector', 'url': 'detector.detector', 'color': 'bg-sky-500', 'hover': 'hover:bg-sky-600'},
        {'text': 'Data Cleansing', 'url': 'cleansing.cleansing_home', 'color': 'bg-sky-500', 'hover': 'hover:bg-sky-600'},
        {'text': 'Delimiter', 'url': 'delimiter.delimiter_tool', 'color': 'bg-sky-500', 'hover': 'hover:bg-sky-600'}
    ]
    return render_template('landing.html', 
                           title="Online Advance Cleansing", 
                           subtitle="Pilih salah satu alat untuk memulai", 
                           buttons=cleansing_submenu,
                           show_back_button=True)

@home_bp.route('/analysis')
@login_required
@role_required(['admin', 'private']) 
def analysis_menu():
    """
    Route untuk sub-menu Analysis.
    """
    analysis_submenu = [
        {'text': 'CRM', 'url': 'analysis_crm.analysis_crm_home', 'color': 'bg-emerald-500', 'hover': 'hover:bg-emerald-600'},
        {'text': 'Social Media', 'url': '#', 'color': 'bg-emerald-500', 'hover': 'hover:bg-emerald-600', 'disabled': True, 'tooltip': 'Coming Soon'}
    ]
    return render_template('landing.html', 
                           title="Analysis Tools", 
                           subtitle="Pilih salah satu alat untuk memulai", 
                           buttons=analysis_submenu,
                           show_back_button=True)


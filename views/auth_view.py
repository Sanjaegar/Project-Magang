"""
File ini berisi semua route dan logika untuk otentikasi pengguna,
termasuk login, registrasi, dan logout.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from utils.db_utils import get_db_connection
import psycopg2
import psycopg2.extras

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Menangani registrasi pengguna baru."""
    if request.method == 'POST':
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('SELECT * FROM users WHERE username = %s', (username,))
        user = cur.fetchone()

        if user:
            flash('Username sudah ada. Silakan pilih username lain.', 'error')
            cur.close()
            conn.close()
            return redirect(url_for('auth.register'))
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        try:
            cur.execute(
                'INSERT INTO users (email, username, password_hash, role) VALUES (%s, %s, %s, %s)',
                (email, username, hashed_password, role)
            )
            conn.commit()
            flash('Registrasi berhasil! Silakan login.', 'success')
            return redirect(url_for('auth.login'))
        except psycopg2.Error as e:
            conn.rollback()
            flash(f'Terjadi kesalahan saat registrasi: {e}', 'error')
            return redirect(url_for('auth.register'))
        finally:
            cur.close()
            conn.close()

    return render_template('register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Menangani proses login pengguna."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute('SELECT * FROM users WHERE username = %s', (username,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash('Login berhasil!', 'success')
            return redirect(url_for('home.landing_page'))
        else:
            flash('Login gagal. Periksa kembali username dan password Anda.', 'error')
            return redirect(url_for('auth.login'))

    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    """Menghapus sesi pengguna."""
    session.clear()
    flash('Anda telah berhasil logout.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    """Langkah 1: Pengguna memasukkan username untuk verifikasi."""
    if request.method == 'POST':
        username = request.form.get('username')
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('SELECT id FROM users WHERE username = %s', (username,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        
        if user:
            return redirect(url_for('auth.reset_password_with_username', username=username))
        else:
            flash(f'Username "{username}" tidak ditemukan.', 'error')
            return redirect(url_for('auth.forgot_password'))
            
    return render_template('forgot_password.html')

@auth_bp.route('/reset_password/<username>', methods=['GET', 'POST'])
def reset_password_with_username(username):
    """Langkah 2: Menampilkan form untuk memasukkan password baru dan memprosesnya."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id FROM users WHERE username = %s', (username,))
    user = cur.fetchone()
    
    if not user:
        cur.close()
        conn.close()
        flash('Username tidak valid.', 'error')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            flash('Password dan konfirmasi password tidak cocok.', 'error')
            return render_template('reset_password_form.html', username=username)
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        try:
            cur.execute('UPDATE users SET password_hash = %s WHERE username = %s', (hashed_password, username))
            conn.commit()
            flash('Password Anda berhasil direset! Silakan login dengan password baru.', 'success')
            return redirect(url_for('auth.login'))
        except psycopg2.Error as e:
            conn.rollback()
            flash(f'Terjadi kesalahan saat mereset password: {e}', 'error')
        finally:
            cur.close()
            conn.close()

    return render_template('reset_password_form.html', username=username)

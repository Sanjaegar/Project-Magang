import os
import webbrowser
from threading import Timer
from flask import Flask, session, g, redirect, url_for
from functools import wraps
from views.detector_view import detector_bp
from views.cleansing_view import cleansing_bp
from views.delimiter_view import delimiter_bp
from views.home_view import home_bp
from views.analysis_crm_view import analysis_crm_bp
from views.auth_view import auth_bp 

from utils.db_utils import init_db

def create_app():
    """Membuat dan mengkonfigurasi instance aplikasi Flask."""
    app = Flask(__name__, template_folder='templates')
    UPLOAD_FOLDER = 'uploads'
    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB
    app.config['SECRET_KEY'] = 'kunci-rahasia-yang-sangat-aman-dan-unik'

    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

    with app.app_context():
        init_db()

    app.register_blueprint(home_bp) 
    app.register_blueprint(auth_bp) 
    app.register_blueprint(detector_bp)
    app.register_blueprint(cleansing_bp)
    app.register_blueprint(delimiter_bp)
    app.register_blueprint(analysis_crm_bp) 

    @app.context_processor
    def inject_user():
        user_info = None
        if 'user_id' in session:
            user_info = {
                'username': session.get('username'),
                'role': session.get('role')
            }
        return dict(current_user=user_info)

    return app

app = create_app()

def open_app():
    """Membuka tab browser untuk aplikasi lokal."""
    webbrowser.open_new('http://127.0.0.1:5000/')

if __name__ == '__main__':
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        Timer(1, open_app).start()
    app.run(port=5000, debug=True)


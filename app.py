from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import pooling

# Load environment variables from .env if present
load_dotenv()

DB_CONFIG = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', '3306')),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'client_onboarding')
}

SECRET_KEY = os.getenv('SECRET_KEY', 'change-me')

# Initialize connection pool
cnxpool = pooling.MySQLConnectionPool(
    pool_name="onboarding_pool",
    pool_size=5,
    **DB_CONFIG
)

app = Flask(__name__)
app.secret_key = SECRET_KEY

# Allowed service options (edit to match your Google Form)
SERVICE_OPTIONS = [
    'Data Processing',
    'Reporting',
    'Automation',
    'Consulting'
]

def validate_email(email: str) -> bool:
    if not email:
        return True  # allow empty but not malformed
    return '@' in email and '.' in email and ' ' not in email

def sanitize_text(value: str, max_len: int = 255) -> str:
    value = (value or '').strip()
    return value[:max_len]

@app.route('/', methods=['GET', 'POST'])
def form():
    if request.method == 'POST':
        # Honeypot field to deter simple bots
        if request.form.get('website'):
            flash('Submission blocked by anti-bot check.', 'error')
            return redirect(url_for('form'))

        client_name = sanitize_text(request.form.get('client_name'), 150)
        company_name = sanitize_text(request.form.get('company_name'), 150)
        contact_email = sanitize_text(request.form.get('contact_email'), 200)
        phone = sanitize_text(request.form.get('phone'), 50)
        onboarding_date = request.form.get('onboarding_date')
        services = request.form.getlist('services')  # list
        notes = sanitize_text(request.form.get('notes'), 2000)

        errors = []
        if not client_name:
            errors.append('Client name is required.')
        if not company_name:
            errors.append('Company name is required.')
        if contact_email and not validate_email(contact_email):
            errors.append('Please enter a valid email address.')
        if services:
            invalid = [s for s in services if s not in SERVICE_OPTIONS]
            if invalid:
                errors.append('Invalid service selection.')

        # Normalize date
        parsed_date = None
        if onboarding_date:
            try:
                parsed_date = datetime.strptime(onboarding_date, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Onboarding date must be in YYYY-MM-DD format.')

        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('form.html',
                                   service_options=SERVICE_OPTIONS,
                                   form_data=request.form)

        services_csv = ', '.join(services) if services else None

        # Insert into MySQL
        query = (
            "INSERT INTO clients (client_name, company_name, contact_email, phone, onboarding_date, services, notes) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)"
        )
        params = (
            client_name,
            company_name,
            contact_email or None,
            phone or None,
            parsed_date,
            services_csv,
            notes or None
        )

        try:
            cnx = cnxpool.get_connection()
            with cnx.cursor() as cur:
                cur.execute(query, params)
            cnx.commit()
        except mysql.connector.Error as err:
            app.logger.exception('Database error: %s', err)
            flash('Could not save your submission. Please try again later.', 'error')
            return render_template('form.html',
                                   service_options=SERVICE_OPTIONS,
                                   form_data=request.form)
        finally:
            try:
                cnx.close()
            except Exception:
                pass

        return redirect(url_for('success'))

    # GET
    return render_template('form.html', service_options=SERVICE_OPTIONS, form_data={})

@app.route('/success')
def success():
    return render_template('success.html')

@app.route('/health')
def health():
    # basic health check
    try:
        cnx = cnxpool.get_connection()
        with cnx.cursor() as cur:
            cur.execute('SELECT 1')
            cur.fetchone()
        cnx.close()
        return {'status': 'ok'}, 200
    except Exception as e:
        return {'status': 'error', 'detail': str(e)}, 500

# if __name__ == '__main__':
#     # For LAN sharing, set host='0.0.0.0'. Change port if needed via .env
#     app.run(
#         host=os.getenv('FLASK_HOST', '127.0.0.1'),
#         port=int(os.getenv('FLASK_PORT', '5000')),
#         debug=os.getenv('FLASK_DEBUG', 'False') == 'True'
#     )

if __name__ == '__main__':
    # Production WSGI server for cloud (Render), still works locally
    from waitress import serve
    import os
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('PORT', os.getenv('FLASK_PORT', '5000')))
    print(f"Starting Waitress on {host}:{port}")
    serve(app, host=host, port=port)
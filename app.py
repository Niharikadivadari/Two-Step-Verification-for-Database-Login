import mysql.connector
import bcrypt
import pyotp
import qrcode
import io
import base64
import random
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_session import Session
from mysql.connector import Error

app = Flask(__name__)

# Flask Session Configuration
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.config["SECRET_KEY"] = "supersecretkey" # Change this for production!
Session(app)

# =================================================================
# SECTION 1: DATABASE CONFIGURATION
# =================================================================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",            
    "password": "Rohith", # Set by user
    "database": "auth_demo"
}

# =================================================================
# SECTION 2: SECURITY UTILITY FUNCTIONS
# =================================================================

def hash_password(password):
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def generate_otp_secret():
    return pyotp.random_base32()

def get_qr_base64(username, secret):
    uri = pyotp.totp.TOTP(secret).provisioning_uri(name=username, issuer_name="MySQL_2FA_System")
    img = qrcode.make(uri)
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

def get_db_connection(user=DB_CONFIG["user"], password=DB_CONFIG["password"]):
    try:
        return mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=user,
            password=password,
            database=DB_CONFIG["database"]
        )
    except Error as e:
        print(f"[ERROR] Could not connect to MySQL: {e}")
        return None

# =================================================================
# SECTION 3: FLASK ROUTES
# =================================================================

@app.route('/')
def index():
    return render_template('index.html')

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage

# =================================================================
# EMAIL CONFIGURATION (Update with your SMTP details)
# =================================================================
SMTP_CONFIG = {
    "server": "smtp.gmail.com",
    "port": 587,
    "email": "rohithcherukuri816@gmail.com",
    "password": "umritaxpedkaabnc" # Obtain this from Google App Passwords
}

def send_credentials_email(user_email, full_name, username, password, otp_secret, qr_base64):
    """
    Sends an email to the student with their credentials and 2FA QR code attachment.
    """
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_CONFIG["email"]
        msg['To'] = user_email
        msg['Subject'] = "Your University Student Portal Credentials"

        # Email body
        body = f"""
        Hello {full_name},

        Your student account has been created by the administrator.
        
        Login Credentials:
        Username: {username}
        Password: {password}

        Security Instructions:
        1. Log in to the portal.
        2. You will be asked for a 2FA code.
        3. Scan the attached QR code with your Google Authenticator app, 
           or manually enter this Secret Key: {otp_secret}
        
        Note: If you want you can change the Password. Please do not share the password with anyone

        Stay Secure,
        System Admin
        """
        msg.attach(MIMEText(body, 'plain'))

        # Attach QR Code Image
        img_data = base64.b64decode(qr_base64)
        image = MIMEImage(img_data, name="2FA_QR_Code.png")
        image.add_header('Content-ID', '<qr_code>')
        msg.attach(image)

        # Connect and send
        server = smtplib.SMTP(SMTP_CONFIG["server"], SMTP_CONFIG["port"])
        server.starttls()
        server.login(SMTP_CONFIG["email"], SMTP_CONFIG["password"])
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] {e}")
        return False

def send_admin_otp_email(otp):
    """
    Sends a 6-digit OTP to the admin's email.
    """
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_CONFIG["email"]
        msg['To'] = SMTP_CONFIG["email"] # Admin email
        msg['Subject'] = "Admin Access - Your One-Time Password"

        body = f"Hello Admin, \n\nYour 6-digit OTP for portal access is: {otp}\n\nThis code is valid for this session only."
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP(SMTP_CONFIG["server"], SMTP_CONFIG["port"])
        server.starttls()
        server.login(SMTP_CONFIG["email"], SMTP_CONFIG["password"])
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"[ADMIN OTP ERROR] {e}")
        return False

@app.route('/register', methods=['GET', 'POST'])
def register():
    if not session.get('admin_logged_in'):
        flash("Unauthorized!", "error")
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        # Check if already verified for this action
        if not session.get('action_verified'):
            session['pending_action'] = {
                'type': 'register',
                'data': request.form.to_dict()
            }
            return redirect(url_for('verify_action'))

        # If verified, proceed
        data = session['pending_action']['data']
        session.pop('action_verified', None)
        session.pop('pending_action', None)

        full_name = data.get('full_name')
        email = data.get('email')
        username = data.get('username')
        password = data.get('password')
        
        password_hash = hash_password(password)
        otp_secret = generate_otp_secret()
        
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO users (full_name, email, username, password_hash, otp_secret) VALUES (%s, %s, %s, %s, %s)", 
                             (full_name, email, username, password_hash, otp_secret))
                conn.commit()
                qr_code = get_qr_base64(username, otp_secret)
                session['new_user_info'] = {
                    "full_name": full_name, "email": email, "username": username,
                    "password": password, "otp_secret": otp_secret, "qr_code": qr_code
                }
                return redirect(url_for('admin_confirm_user'))
            except Error as e:
                flash(f"Database error: {e}", "error")
            finally:
                conn.close()
    return render_template('register.html')

@app.route('/admin/confirm_user', methods=['GET', 'POST'])
def admin_confirm_user():
    if not session.get('admin_logged_in') or 'new_user_info' not in session:
        return redirect(url_for('admin_dashboard'))
        
    user_info = session['new_user_info']
    
    if request.method == 'POST':
        # Admin clicked "Send to Mail"
        success = send_credentials_email(
            user_info['email'], 
            user_info['full_name'], 
            user_info['username'], 
            user_info['password'], 
            user_info['otp_secret'],
            user_info['qr_code']
        )
        if success:
            flash(f"Credentials successfully sent to {user_info['email']}!", "success")
        else:
            flash(f"Failed to send email. Ensure SMTP is configured correctly.", "error")
        
        session.pop('new_user_info', None)
        return redirect(url_for('admin_dashboard'))
        
    return render_template('admin_qr_view.html', user_info=user_info)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Check for ADMIN credentials FIRST
        if username == ADMIN_USER and password == ADMIN_PASS:
            # Generate 6-digit OTP
            admin_otp = str(random.randint(100000, 999999))
            session['admin_temp_otp'] = admin_otp
            
            if send_admin_otp_email(admin_otp):
                flash("Admin OTP has been sent to your email.", "success")
                return redirect(url_for('admin_verify'))
            else:
                flash("Failed to send Admin OTP. Check SMTP settings.", "error")
            
        # Check for STUDENT credentials in Database
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
                user = cursor.fetchone()
                
                if user and verify_password(password, user['password_hash']):
                    # Password correct! Save user ID in temporary session for Step 2
                    session['temp_user'] = user
                    return redirect(url_for('verify_otp'))
                else:
                    flash("Incorrect username or password.", "error")
            except Error as e:
                flash(f"Database error: {e}", "error")
            finally:
                conn.close()
        else:
            flash("Database connection failed.", "error")
            
    return render_template('login.html')

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if 'temp_user' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        otp_code = request.form.get('otp')
        user = session['temp_user']
        
        totp = pyotp.totp.TOTP(user['otp_secret'])
        if totp.verify(otp_code):
            # Final Login Success!
            session['user_id'] = user['id']
            session['username'] = user['username']
            session.pop('temp_user', None)
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid 2FA code. Please try again.", "error")
            
    return render_template('verify.html')

import datetime

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    # Get user details for dashboard
    conn = get_db_connection()
    user_data = None
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
        user_data = cursor.fetchone()
        conn.close()

    # Demonstrate Read-Only Access
    conn = get_db_connection(user="auth_readonly", password="ReadOnlyPassword123")
    db_name = "Unknown"
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT DATABASE();")
        db_name = cursor.fetchone()[0]
        conn.close()
        
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return render_template('dashboard.html', 
                         username=session['username'], 
                         full_name=user_data['full_name'] if user_data else None,
                         db_name=db_name, 
                         current_time=current_time)

@app.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        if not session.get('action_verified'):
            session['pending_action'] = {
                'type': 'profile_edit',
                'data': request.form.to_dict()
            }
            return redirect(url_for('verify_action'))

        data = session['pending_action']['data']
        session.pop('action_verified', None)
        session.pop('pending_action', None)

        new_name = data.get('full_name')
        new_pass = data.get('password')
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                if new_pass:
                    hashed = hash_password(new_pass)
                    cursor.execute("UPDATE users SET full_name = %s, password_hash = %s WHERE id = %s", 
                                 (new_name, hashed, session['user_id']))
                else:
                    cursor.execute("UPDATE users SET full_name = %s WHERE id = %s", 
                                 (new_name, session['user_id']))
                conn.commit()
                flash("Profile updated!", "success")
                return redirect(url_for('dashboard'))
            except Error as e:
                flash(f"Error: {e}", "error")
            finally:
                conn.close()
                
    conn = get_db_connection()
    user_data = None
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
        user_data = cursor.fetchone()
        conn.close()
    return render_template('edit_profile.html', user=user_data)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# =================================================================
# SECTION 4: ADMIN PORTAL ROUTES
# =================================================================

ADMIN_USER = "Rohith Cherukuri"
ADMIN_PASS = "Rohith123"

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    return redirect(url_for('login'))

@app.route('/admin/verify', methods=['GET', 'POST'])
def admin_verify():
    if 'admin_temp_otp' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        if entered_otp == session.get('admin_temp_otp'):
            session['admin_logged_in'] = True
            session.pop('admin_temp_otp', None)
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid Admin OTP. Please try again.", "error")
            
    return render_template('verify.html', is_admin=True)

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
        
    conn = get_db_connection()
    users = []
    user_count = 0
    if conn:
        cursor = conn.cursor(dictionary=True)
        # Fetch user count
        cursor.execute("SELECT COUNT(*) as count FROM users")
        user_count = cursor.fetchone()['count']
        # Fetch all users
        cursor.execute("SELECT id, username, full_name FROM users")
        users = cursor.fetchall()
        conn.close()
        
    return render_template('admin_dashboard.html', user_count=user_count, users=users)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))

@app.route('/admin/user/edit/<int:user_id>', methods=['GET', 'POST'])
def admin_edit_user(user_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        if not session.get('action_verified'):
            session['pending_action'] = {
                'type': 'admin_edit',
                'data': request.form.to_dict(),
                'target_id': user_id
            }
            return redirect(url_for('verify_action'))

        data = session['pending_action']['data']
        session.pop('action_verified', None)
        session.pop('pending_action', None)

        new_name = data.get('full_name')
        new_username = data.get('username')
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("UPDATE users SET full_name = %s, username = %s WHERE id = %s", 
                             (new_name, new_username, user_id))
                conn.commit()
                flash("User updated.", "success")
                return redirect(url_for('admin_dashboard'))
            except Error as e: flash(f"Error: {e}", "error")
            finally: conn.close()
                
    conn = get_db_connection()
    user = None
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        conn.close()
    return render_template('admin_edit_user.html', user=user)

@app.route('/admin/user/delete/<int:user_id>')
def admin_delete_user(user_id):
    if not session.get('admin_logged_in'): return redirect(url_for('login'))
    
    if not session.get('action_verified'):
        session['pending_action'] = {'type': 'admin_delete', 'target_id': user_id}
        return redirect(url_for('verify_action'))
        
    session.pop('action_verified', None)
    session.pop('pending_action', None)
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            conn.commit()
            flash("User deleted.", "success")
        except Error as e: flash(f"Error: {e}", "error")
        finally: conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/verify_action', methods=['GET', 'POST'])
def verify_action():
    if 'pending_action' not in session:
        return redirect(url_for('index'))
    
    is_admin = session.get('admin_logged_in')
    
    if request.method == 'POST':
        otp_code = request.form.get('otp')
        if is_admin:
            if otp_code == session.get('admin_action_otp'):
                session['action_verified'] = True
                session.pop('admin_action_otp', None)
                # Redirect back to the action trigger
                act = session['pending_action']
                if act['type'] == 'register': return redirect(url_for('register'), code=307)
                if act['type'] == 'admin_edit': return redirect(url_for('admin_edit_user', user_id=act['target_id']), code=307)
                if act['type'] == 'admin_delete': return redirect(url_for('admin_delete_user', user_id=act['target_id']))
        else:
            # Student re-verify with TOTP
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT otp_secret FROM users WHERE id = %s", (session['user_id'],))
                user = cursor.fetchone()
                conn.close()
                if user and pyotp.totp.TOTP(user['otp_secret']).verify(otp_code):
                    session['action_verified'] = True
                    return redirect(url_for('edit_profile'), code=307)
        
        flash("Invalid verification code.", "error")

    # GET request: Trigger OTP if admin
    if is_admin and request.method == 'GET':
        admin_otp = str(random.randint(100000, 999999))
        session['admin_action_otp'] = admin_otp
        send_admin_otp_email(admin_otp)
        flash("Security: A new verification code was sent to your email.", "success")
        
    return render_template('verify.html', is_admin=is_admin, action_verify=True)

if __name__ == "__main__":
    app.run(debug=True)

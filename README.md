# 🛡️ DCAS - Secure Student Portal & 2FA System

![Project Banner](assets/banner.png)

## 📋 Overview
**DCAS** is a high-security automated student portal designed to manage user authentication with Multi-Factor Authentication (MFA). It provides a robust administrative interface for managing student accounts and ensures that every login and critical action is protected by Time-based One-Time Passwords (TOTP) and Email-based OTPs.

Built with **Python**, **Flask**, and **MySQL**, this system implements industry-standard security practices, including password hashing with `bcrypt` and secure credential delivery.

---

## ✨ Key Features

### 🔐 Advanced Authentication
- **Admin MFA**: Admin login is secured via a 6-digit OTP sent directly to the administrator's email.
- **Student 2FA (TOTP)**: Students must use an authenticator app (like Google Authenticator) to verify their identity using a unique TOTP secret.
- **Critical Action Verification**: Sensitive operations (like user deletion or profile editing) require re-verification with OTP/TOTP.

### 👤 User Management
- **Admin Dashboard**: A centralized portal to view, add, edit, and delete student records.
- **Automated Credential Delivery**: Upon account creation, students receive an automated email containing their credentials and a QR code for 2FA setup.
- **QR Code Generation**: Dynamic generation of QR codes for easy TOTP registration.

### 🛡️ Security Architecture
- **Password Hashing**: All passwords are encrypted using `bcrypt` before storage.
- **Read-Only Database Access**: Post-login interactions use a dedicated "read-only" database user for enhanced protection against SQL injection and unauthorized data modification.
- **Secure Sessions**: Uses filesystem-based session management for persistent and secure user states.

---

## 🛠️ Technology Stack
- **Backend:** Flask (Python)
- **Database:** MySQL
- **Security:** Bcrypt (Hashing), PyOTP (TOTP)
- **Communication:** SMTPLib (Email automation)
- **Utilities:** QRcode (Python), Pillow (Image processing)

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.8+
- MySQL Server
- A Gmail account (for SMTP credential delivery)

### 2. Installation
Clone the repository and install the dependencies:
```bash
pip install -r requirements.txt
```

### 3. Database Setup
1. Open your MySQL terminal.
2. Execute the `setup.sql` script:
   ```sql
   SOURCE path/to/setup.sql;
   ```
3. Update the `DB_CONFIG` in `app.py` with your MySQL credentials:
   ```python
   DB_CONFIG = {
       "host": "localhost",
       "user": "root",
       "password": "YOUR_PASSWORD",
       "database": "auth_demo"
   }
   ```

### 4. SMTP Configuration
For automated emails, update the `SMTP_CONFIG` in `app.py`. Use a [Google App Password](https://myaccount.google.com/apppasswords) if using Gmail.
```python
SMTP_CONFIG = {
    "server": "smtp.gmail.com",
    "port": 587,
    "email": "your-email@gmail.com",
    "password": "your-app-password"
}
```

---

## 🖥️ Usage

### Admin Access
- **Default Username:** `Rohith Cherukuri`
- **Default Password:** `Rohith123`
- **Login:** Navigate to `/login`, enter admin credentials, and check your email for the OTP code.

### Student Access
- Register a student via the Admin Dashboard.
- The student will receive an email with their password and a QR code.
- Use an Authenticator App to scan the QR code for 2FA login.

---

## 📂 Project Structure
```text
.
├── assets/             # Project images and banners
├── static/             # CSS, JS, and Static Assets
├── templates/          # HTML Templates for Flask
├── app.py              # Main Application Logic
├── fix_db.py           # Database Utility Script
├── setup.sql           # Database Initialization Script
└── requirements.txt    # Python Dependencies
```

---

## 📜 License
This project is licensed under the MIT License - see the LICENSE file for details.

---
*Developed with ❤️ for secure educational management.*

# F1 Design 7 Flask Project

This project rebuilds design 7 as a small Flask website using only:

- HTML
- CSS
- JavaScript
- Flask backend
- XAMPP MySQL database
- OpenF1 API for Formula 1 race meetings

## 1. Start XAMPP

1. Open XAMPP Control Panel.
2. Start **Apache** and **MySQL**.
3. Open phpMyAdmin.
4. Import `schema.sql`.

Default database name: `f1_design7`

## 2. Install Python packages

```bash
cd f1_flask_design7
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

For macOS/Linux:

```bash
source venv/bin/activate
pip install -r requirements.txt
```

## 3. Configure environment variables

For local testing, the app can run without SMTP. If SMTP is missing, the verification link is printed in the Flask terminal.

Windows PowerShell example:

```powershell
$env:SECRET_KEY="replace-with-a-long-random-secret"
$env:DB_HOST="localhost"
$env:DB_PORT="3306"
$env:DB_USER="root"
$env:DB_PASSWORD=""
$env:DB_NAME="f1_design7"
$env:SMTP_HOST="smtp.gmail.com"
$env:SMTP_PORT="587"
$env:SMTP_USER="your-email@gmail.com"
$env:SMTP_PASSWORD="your-gmail-app-password"
$env:MAIL_FROM="your-email@gmail.com"
```

macOS/Linux example:

```bash
export SECRET_KEY="replace-with-a-long-random-secret"
export DB_HOST="localhost"
export DB_PORT="3306"
export DB_USER="root"
export DB_PASSWORD=""
export DB_NAME="f1_design7"
export SMTP_HOST="smtp.gmail.com"
export SMTP_PORT="587"
export SMTP_USER="your-email@gmail.com"
export SMTP_PASSWORD="your-gmail-app-password"
export MAIL_FROM="your-email@gmail.com"
```

## 4. Run the app

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## 5. How the verification works

1. User registers.
2. Password is hashed with Werkzeug.
3. User is saved in MySQL with `is_verified = 0`.
4. Flask creates a signed email token.
5. The app sends a verification link to the user's email.
6. User clicks `/verify/<token>`.
7. Flask validates the token and updates `is_verified = 1`.
8. Only verified users can login.

## 6. F1 API display

The frontend JavaScript calls:

```text
/api/f1-races?year=2026
```

Flask then calls OpenF1:

```text
https://api.openf1.org/v1/meetings?year=2026
```

The race meetings are displayed as cards on the Home, Writing, Projects, and Dashboard pages.

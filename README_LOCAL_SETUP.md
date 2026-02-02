# Local (traditional) MySQL setup — no Docker

## Versions (both machines should match)
- Python: **3.12.x** (required because your repo pins **Django 6.0**)
- MySQL: 8.0+ recommended

## 1) Create the MySQL database + user (recommended)
Run in MySQL shell:

```sql
CREATE DATABASE project_data_base CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'project_user'@'localhost' IDENTIFIED BY 'project_pass';
GRANT ALL PRIVILEGES ON project_data_base.* TO 'project_user'@'localhost';
FLUSH PRIVILEGES;
```

If your MySQL is remote (or you're using XAMPP), adjust host/port.

## 2) Create your `.env`
Copy `.env.example` to `.env` and fill values:

```bash
cp .env.example .env
```

## 3) Install + run
### macOS / Linux
```bash
./scripts/bootstrap.sh
```

### Windows (PowerShell)
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\bootstrap.ps1
```

## 4) Create admin user (once)
```bash
python manage.py createsuperuser
```

## If `mysqlclient` fails to install
Edit `.env`:
```
USE_PYMYSQL=1
```
Then rerun the bootstrap script.

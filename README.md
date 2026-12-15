# OPD Management System

A Flask and SQLite hospital management prototype for managing patient registration, outpatient appointments, doctor workflows, patient visits, admissions and hospital inventory.

## Features
- Patient registration and login
- OPD appointment booking
- Doctor dashboard and appointment management
- Patient visit records
- Bed admission workflow
- Inventory management
- Role-based patient, doctor and inventory access

## Technology Stack
- Python and Flask
- SQLite
- HTML, CSS, JavaScript and Jinja templates
- Werkzeug password hashing

## Demo Login

There are **no verified default demo credentials documented in the current source**. The repository contains a local SQLite database, but its existing account records and passwords have not been independently verified.

- **Patient:** Use the patient registration page to create a fresh local demo account.
- **Doctor:** Use an existing doctor account only if you have verified its credentials in your own local test database.
- **Inventory manager:** Use an existing inventory account only if you have verified its credentials locally.

Do not publish real patient information or reuse credentials from an existing database. Use fictional test records for demonstrations.

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

## Database
The application uses the local SQLite database. Back up the database before making schema changes. Do not commit a database containing real patient information.

## Security Notes
This is an educational prototype, not a certified hospital information system. Do not use it to store real patient records without a professional security, privacy and compliance review.

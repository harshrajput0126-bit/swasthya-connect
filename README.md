# Swasthya Connect

A digital healthcare management application built using Flask, SQLite, Python and Graftcode.

## Features
- Patient registration and login
- Doctor registration and login
- Admin doctor verification
- Patient medical records
- Digital prescriptions
- Password hashing
- Graftcode registration validation
- Graftcode health check

## Graftcode Integration
Graftcode provides:
- Service health check
- Patient and doctor registration validation
- Name, email and Indian mobile number validation

Passwords are never sent to the Graftcode validation service.

## Technology
- Python
- Flask
- SQLite
- Werkzeug
- Graftcode
- HTML, CSS, JavaScript

## Installation

1. Clone this repository.
2. Create a virtual environment:
   python -m venv .venv
3. Activate it:
   .venv\Scripts\Activate.ps1
4. Install dependencies:
   pip install -r requirements.txt
5. Set Flask secret key:
   $env:FLASK_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
6. Configure Graftcode service and start its WebSocket endpoint at localhost:8081.
7. Start application:
   python app.py

Open http://127.0.0.1:5000

## Graftcode Health Check
Visit /graft-check to verify the service connection.

## Security
- Never publish passwords, API keys or project keys.
- Database files and local secrets are excluded.
- Use demo data only.
- Additional security review is required before real-world healthcare use.

## Version
1.0.0

Built with Graftcode and EtriqAi.

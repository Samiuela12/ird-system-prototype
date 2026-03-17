IRD DATABASE SYSTEM — TONGA RSE UNIT
=====================================
Built by Samiuela Taukafa | Portfolio Project

WHAT THIS IS
------------
A full-stack web application simulating the In-Country Recruitment Database
(IRD) used by the Tonga RSE Unit, Ministry of Internal Affairs.

Built with:
  - Python + Flask (backend server)
  - SQLite (real database file: ird.db)
  - HTML / CSS / JavaScript (frontend)

This is a portfolio demonstration project built to show understanding of
database coordination, systems design, and the IRD Coordinator role.

HOW TO RUN
----------
1. Make sure Python is installed on your computer
   (Download from: https://www.python.org/downloads/)

2. Double-click: START_IRD_SYSTEM.bat

3. Wait for the server to start (takes about 5 seconds)

4. Open your browser and go to: http://127.0.0.1:5000

5. The system is now running with a real SQLite database.

WHAT YOU CAN DO
---------------
- View and search 28 registered RSE workers
- Add new workers (saved to database permanently)
- Edit worker records and update their status
- Delete worker records
- View employer quota and fill rates
- Browse recruitment records by season
- Resolve compliance issues (saved to database)
- View system user access levels
- Generate report summaries

DATABASE
--------
The database file is: ird.db
It is created automatically on first run.
All changes you make are saved here permanently.

STOPPING THE SYSTEM
-------------------
Press CTRL+C in the command window, or just close it.

FILES
-----
  app.py                  — Python backend server
  ird.db                  — SQLite database (created on first run)
  templates/index.html    — Frontend interface
  requirements.txt        — Python dependencies
  START_IRD_SYSTEM.bat    — Windows launcher
  README.txt              — This file

from flask import Flask, jsonify, request, render_template
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)

# Support both Render and Railway (and any other cloud host)
IS_CLOUD = os.environ.get('RENDER') or os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RAILWAY_PROJECT_ID')
DB_PATH = '/tmp/ird.db' if IS_CLOUD else os.path.join(os.path.dirname(__file__), 'ird.db')

# ══════════════════════════════════════════
# DATABASE SETUP
# ══════════════════════════════════════════

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript('''
        CREATE TABLE IF NOT EXISTS workers (
            id          TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            dob         TEXT,
            island      TEXT,
            village     TEXT,
            passport    TEXT,
            expiry      TEXT,
            seasons     INTEGER DEFAULT 0,
            status      TEXT DEFAULT 'Pending',
            employer_id TEXT,
            gender      TEXT,
            phone       TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at  TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS employers (
            id          TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            region      TEXT,
            industry    TEXT,
            quota       INTEGER DEFAULT 0,
            current     INTEGER DEFAULT 0,
            status      TEXT DEFAULT 'Active'
        );

        CREATE TABLE IF NOT EXISTS recruitment_records (
            id          TEXT PRIMARY KEY,
            worker_id   TEXT,
            employer_id TEXT,
            season      TEXT,
            departure   TEXT,
            return_date TEXT,
            status      TEXT DEFAULT 'Active',
            FOREIGN KEY (worker_id) REFERENCES workers(id),
            FOREIGN KEY (employer_id) REFERENCES employers(id)
        );

        CREATE TABLE IF NOT EXISTS compliance_issues (
            id          TEXT PRIMARY KEY,
            worker_id   TEXT,
            issue       TEXT,
            detail      TEXT,
            raised      TEXT,
            priority    TEXT DEFAULT 'Medium',
            resolved    INTEGER DEFAULT 0,
            FOREIGN KEY (worker_id) REFERENCES workers(id)
        );

        CREATE TABLE IF NOT EXISTS system_users (
            id          TEXT PRIMARY KEY,
            name        TEXT,
            office      TEXT,
            level       TEXT,
            last_login  TEXT,
            status      TEXT DEFAULT 'Active'
        );

        CREATE TABLE IF NOT EXISTS activity_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            action      TEXT,
            detail      TEXT,
            user_name   TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        );
    ''')

    # Always clear and reseed on startup — guarantees data loads on any cloud host
    c.executescript('''
        DELETE FROM activity_log;
        DELETE FROM system_users;
        DELETE FROM compliance_issues;
        DELETE FROM recruitment_records;
        DELETE FROM employers;
        DELETE FROM workers;
    ''')
    seed_data(c)

    conn.commit()
    conn.close()

def seed_data(c):
    workers = [
        ('W-0001','Tevita Fifita','1988-03-12','Tongatapu','Vaini','PA102344','2027-08-01',5,'Eligible','E-001','M',''),
        ('W-0002','Mele Taufa','1992-07-22',"Ha'apai",'Pangai','PA209811','2026-11-15',3,'Eligible','E-002','F',''),
        ('W-0003','Siosaia Tonga','1995-01-08',"Vava'u",'Neiafu','PA311042','2025-04-30',2,'Non-Compliant','E-001','M',''),
        ('W-0004','Losaline Havili','1990-09-14','Tongatapu',"Nuku'alofa",'PA418766','2028-02-20',4,'Eligible','E-003','F',''),
        ('W-0005','Pita Moana','1986-05-03',"'Eua",'Ohonua','PA522931','2027-06-10',6,'Eligible','E-002','M',''),
        ('W-0006','Tupou Vailea','1998-12-19','Tongatapu','Kolomotua','PA601234','2026-09-05',1,'Pending','','F',''),
        ('W-0007','Sione Latu','1991-04-27',"Vava'u",'Holonga','PA714822','2028-01-18',3,'Eligible','E-004','M',''),
        ('W-0008','Mafua Taufa','1994-08-11',"Ha'apai",'Fotua','PA808491','2027-03-22',2,'Eligible','E-001','M',''),
        ('W-0009','Latu Fifita','1989-02-15','Tongatapu',"Mu'a",'PA923644','2026-07-30',4,'Eligible','E-003','M',''),
        ('W-0010','Salote Taumoepeau','1993-11-07','Tongatapu','Vaini','PA103782','2025-12-01',3,'Pending','','F',''),
        ('W-0011','Viliami Taufa','1987-06-23',"Vava'u",'Toula','PA114591','2028-05-14',7,'Eligible','E-002','M',''),
        ('W-0012','Ana Fifita','1996-09-30','Tongatapu','Tatakamotonga','PA220033','2027-10-09',2,'Eligible','E-004','F',''),
        ('W-0013','Hemi Taufa','1984-01-17',"Ha'apai",'Lifuka','PA330141','2026-04-20',8,'Eligible','E-001','M',''),
        ('W-0014','Sione Fifita','1997-07-04','Tongatapu','Lapaha','PA441892','2025-08-15',1,'Non-Compliant','','M',''),
        ('W-0015','Malia Taufa','1992-03-28',"'Eua","'Eua Village",'PA558204','2027-11-28',3,'Eligible','E-003','F',''),
        ('W-0016','Taniela Moana','1990-10-12',"Vava'u",'Utungake','PA661045','2028-06-02',4,'Eligible','E-002','M',''),
        ('W-0017','Finau Taufa','1995-05-19','Niuas','Hihifo','PA770322','2026-01-25',2,'Pending','','M',''),
        ('W-0018','Lisi Havili','1988-08-06','Tongatapu','Holeva','PA882199','2027-09-14',5,'Eligible','E-004','F',''),
        ('W-0019','Semisi Tonga','1993-12-31',"Ha'apai",'Pangai','PA990087','2026-03-10',3,'Pending','','M',''),
        ('W-0020','Lupe Fifita','1999-02-14','Tongatapu',"Nuku'alofa",'PA102033','2028-07-19',1,'Eligible','E-001','F',''),
        ('W-0021','Peni Taufa','1986-07-09',"Vava'u",'Neiafu','PA112944','2027-02-05',6,'Eligible','E-003','M',''),
        ('W-0022','Keleni Moana','1994-04-21','Tongatapu','Vaini','PA224011','2025-10-30',2,'Non-Compliant','','F',''),
        ('W-0023','Samu Taumoepeau','1991-09-03',"Ha'apai",'Fotua','PA332198','2027-12-22',4,'Eligible','E-002','M',''),
        ('W-0024','Nita Havili','1996-06-15','Tongatapu',"Mu'a",'PA441077','2028-04-08',2,'Eligible','E-004','F',''),
        ('W-0025','Timote Latu','1989-11-27',"'Eua",'Ohonua','PA558833','2026-08-17',5,'Eligible','E-001','M',''),
        ('W-0026','Ofa Tonga','1997-01-08',"Vava'u",'Holonga','PA660291','2027-05-24',1,'Pending','','F',''),
        ('W-0027','Lose Fifita','1985-03-22','Niuas','Tafahi','PA771482','2027-08-30',7,'Eligible','E-003','F',''),
        ('W-0028','Manu Taufa','1993-06-10','Tongatapu','Tatakamotonga','PA882900','2028-01-11',3,'Eligible','E-002','M',''),
    ]
    c.executemany('INSERT INTO workers (id,name,dob,island,village,passport,expiry,seasons,status,employer_id,gender,phone) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)', workers)

    employers = [
        ('E-001',"Hawke's Bay Orchards Ltd","Hawke's Bay",'Horticulture',8,6,'Active'),
        ('E-002','Marlborough Vines Co.','Marlborough','Viticulture',7,6,'Active'),
        ('E-003','Bay of Plenty Fresh Ltd','Bay of Plenty','Horticulture',6,5,'Active'),
        ('E-004','Canterbury Harvest Group','Canterbury','Horticulture',5,4,'Active'),
        ('E-005','Gisborne Citrus Farms','Gisborne','Horticulture',4,0,'Pending Renewal'),
    ]
    c.executemany('INSERT INTO employers VALUES (?,?,?,?,?,?,?)', employers)

    records = [
        ('REC-001','W-0001','E-001','2025','2025-03-15','2025-11-20','Completed'),
        ('REC-002','W-0002','E-002','2025','2025-04-01','2025-12-10','Active'),
        ('REC-003','W-0004','E-003','2025','2025-03-28','2025-11-30','Active'),
        ('REC-004','W-0005','E-002','2025','2025-04-10','2025-12-15','Active'),
        ('REC-005','W-0007','E-004','2025','2025-03-20','2025-11-25','Active'),
        ('REC-006','W-0008','E-001','2025','2025-04-05','2025-12-01','Active'),
        ('REC-007','W-0009','E-003','2025','2025-03-18','2025-11-22','Active'),
        ('REC-008','W-0011','E-002','2025','2025-04-12','2025-12-18','Active'),
        ('REC-009','W-0012','E-004','2025','2025-03-25','2025-11-28','Active'),
        ('REC-010','W-0013','E-001','2025','2025-04-03','2025-12-08','Active'),
        ('REC-011','W-0001','E-001','2024','2024-03-14','2024-11-19','Completed'),
        ('REC-012','W-0005','E-002','2024','2024-04-08','2024-12-12','Completed'),
        ('REC-013','W-0011','E-003','2024','2024-03-22','2024-11-26','Completed'),
        ('REC-014','W-0016','E-002','2025','2025-04-15','2025-12-20','Active'),
        ('REC-015','W-0018','E-004','2025','2025-03-30','2025-12-05','Active'),
    ]
    c.executemany('INSERT INTO recruitment_records VALUES (?,?,?,?,?,?,?)', records)

    issues = [
        ('CI-001','W-0003','Passport Expired','Expired 30 Apr 2025. Renewal required before deployment.','2025-05-02','High',0),
        ('CI-002','W-0014','Passport Expiry Soon','Expires 15 Aug 2025. Worker must renew within 30 days.','2025-06-01','High',0),
        ('CI-003','W-0022','Overstay — Season 2024','Did not return by confirmed date. NZ Immigration notified.','2024-12-15','Critical',0),
        ('CI-004','W-0006','Incomplete Documents','Medical clearance form not submitted. Required before processing.','2026-01-10','Medium',0),
        ('CI-005','W-0017','Reference Check Pending','Employer reference from Season 2024 outstanding.','2026-02-14','Medium',0),
    ]
    c.executemany('INSERT INTO compliance_issues VALUES (?,?,?,?,?,?,?)', issues)

    users = [
        ('USR-01','Samiuela Taukafa',"OED / MIA — Nuku'alofa",'IRD Coordinator (Full Access)','Today, 8:47am','Active'),
        ('USR-02','Leinolo Lakai','Deputy CEO — MIA','Read Only + Reports','Yesterday, 2:10pm','Active'),
        ('USR-03','Mele Taufa',"Ha'apai Labour Office",'Data Entry','Today, 9:14am','Active'),
        ('USR-04','Siosaia Moana',"Vava'u Labour Office",'Data Entry','3 days ago','Active'),
        ('USR-05','IRD Admin NZ','PLF IT Team — Australia','System Administrator','2 days ago','Active'),
        ('USR-06','Tevita Havili',"'Eua District Office",'Data Entry','1 week ago','Active'),
        ('USR-07','Pacific IRD Monitor','PLF Pacific Team','Read Only','5 days ago','Active'),
        ('USR-08','Niuas Field Officer','Niuas Labour Unit','Data Entry','2 weeks ago','Inactive'),
    ]
    c.executemany('INSERT INTO system_users VALUES (?,?,?,?,?,?)', users)

    logs = [
        ('Worker Added','3 new worker records added — Ha\'apai office','Mele Taufa'),
        ('Compliance Flag','Passport expiry flag raised — Sione Fifita (W-0014)','System'),
        ('Audit Completed','Compliance audit completed — Season 2025 records','Samiuela T.'),
        ('Employer Added','New employer registered — Hawke\'s Bay Orchards Ltd','IRD Admin NZ'),
        ('Report Submitted','Weekly report submitted to Deputy CEO, MIA','Samiuela T.'),
    ]
    c.executemany('INSERT INTO activity_log (action, detail, user_name) VALUES (?,?,?)', logs)

# ══════════════════════════════════════════
# API ROUTES
# ══════════════════════════════════════════

@app.route('/')
def index():
    return render_template('index.html')

# ── WORKERS ──
@app.route('/api/workers', methods=['GET'])
def get_workers():
    conn = get_db()
    status = request.args.get('status', '')
    island = request.args.get('island', '')
    search = request.args.get('search', '')
    query = 'SELECT * FROM workers WHERE 1=1'
    params = []
    if status:
        query += ' AND status = ?'; params.append(status)
    if island:
        query += ' AND island = ?'; params.append(island)
    if search:
        query += ' AND (name LIKE ? OR id LIKE ?)'; params += [f'%{search}%', f'%{search}%']
    query += ' ORDER BY id'
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/workers', methods=['POST'])
def add_worker():
    conn = get_db()
    data = request.json
    existing = conn.execute('SELECT id FROM workers ORDER BY id DESC LIMIT 1').fetchone()
    if existing:
        last_num = int(existing['id'].replace('W-',''))
        new_id = f'W-{str(last_num + 1).zfill(4)}'
    else:
        new_id = 'W-0001'
    conn.execute(
        'INSERT INTO workers (id,name,dob,island,village,passport,expiry,seasons,status,employer_id,gender,phone) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
        (new_id, data.get('name',''), data.get('dob',''), data.get('island',''),
         data.get('village',''), data.get('passport',''), data.get('expiry',''),
         0, 'Pending', '', data.get('gender','M'), data.get('phone',''))
    )
    conn.execute('INSERT INTO activity_log (action,detail,user_name) VALUES (?,?,?)',
        ('Worker Registered', f"New worker added: {data.get('name','')} ({new_id})", 'Samiuela T.'))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'id': new_id})

@app.route('/api/workers/<worker_id>', methods=['GET'])
def get_worker(worker_id):
    conn = get_db()
    worker = conn.execute('SELECT * FROM workers WHERE id = ?', (worker_id,)).fetchone()
    if not worker:
        return jsonify({'error': 'Not found'}), 404
    records = conn.execute('''
        SELECT r.*, e.name as employer_name FROM recruitment_records r
        LEFT JOIN employers e ON r.employer_id = e.id
        WHERE r.worker_id = ? ORDER BY r.season DESC
    ''', (worker_id,)).fetchall()
    employer = None
    if worker['employer_id']:
        employer = conn.execute('SELECT * FROM employers WHERE id = ?', (worker['employer_id'],)).fetchone()
    conn.close()
    return jsonify({
        'worker': dict(worker),
        'records': [dict(r) for r in records],
        'employer': dict(employer) if employer else None
    })

@app.route('/api/workers/<worker_id>', methods=['PUT'])
def update_worker(worker_id):
    conn = get_db()
    data = request.json
    conn.execute('''
        UPDATE workers SET name=?, dob=?, island=?, village=?, passport=?, expiry=?,
        status=?, employer_id=?, gender=?, phone=?, updated_at=CURRENT_TIMESTAMP
        WHERE id=?
    ''', (data.get('name'), data.get('dob'), data.get('island'), data.get('village'),
          data.get('passport'), data.get('expiry'), data.get('status'),
          data.get('employer_id',''), data.get('gender'), data.get('phone',''), worker_id))
    conn.execute('INSERT INTO activity_log (action,detail,user_name) VALUES (?,?,?)',
        ('Worker Updated', f'Record updated: {worker_id}', 'Samiuela T.'))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/workers/<worker_id>', methods=['DELETE'])
def delete_worker(worker_id):
    conn = get_db()
    worker = conn.execute('SELECT name FROM workers WHERE id=?', (worker_id,)).fetchone()
    conn.execute('DELETE FROM workers WHERE id=?', (worker_id,))
    conn.execute('INSERT INTO activity_log (action,detail,user_name) VALUES (?,?,?)',
        ('Worker Deleted', f'Record removed: {worker["name"]} ({worker_id})', 'Samiuela T.'))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ── EMPLOYERS ──
@app.route('/api/employers', methods=['GET'])
def get_employers():
    conn = get_db()
    rows = conn.execute('SELECT * FROM employers ORDER BY id').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ── RECRUITMENT ──
@app.route('/api/recruitment', methods=['GET'])
def get_recruitment():
    season = request.args.get('season', '')
    conn = get_db()
    query = '''
        SELECT r.*, w.name as worker_name, e.name as employer_name
        FROM recruitment_records r
        LEFT JOIN workers w ON r.worker_id = w.id
        LEFT JOIN employers e ON r.employer_id = e.id
        WHERE 1=1
    '''
    params = []
    if season:
        query += ' AND r.season = ?'; params.append(season)
    query += ' ORDER BY r.season DESC, r.id'
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/recruitment', methods=['POST'])
def add_recruitment():
    conn = get_db()
    data = request.json
    existing = conn.execute('SELECT id FROM recruitment_records ORDER BY id DESC LIMIT 1').fetchone()
    last_num = int(existing['id'].replace('REC-','')) if existing else 0
    new_id = f'REC-{str(last_num + 1).zfill(3)}'
    conn.execute(
        'INSERT INTO recruitment_records VALUES (?,?,?,?,?,?,?)',
        (new_id, data['worker_id'], data['employer_id'], data['season'],
         data.get('departure',''), data.get('return_date',''), 'Active')
    )
    conn.execute('INSERT INTO activity_log (action,detail,user_name) VALUES (?,?,?)',
        ('Recruitment Record Added', f'New record {new_id} — Season {data["season"]}', 'Samiuela T.'))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'id': new_id})

# ── COMPLIANCE ──
@app.route('/api/compliance', methods=['GET'])
def get_compliance():
    conn = get_db()
    rows = conn.execute('''
        SELECT c.*, w.name as worker_name FROM compliance_issues c
        LEFT JOIN workers w ON c.worker_id = w.id
        WHERE c.resolved = 0 ORDER BY
        CASE c.priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/compliance/<issue_id>/resolve', methods=['POST'])
def resolve_compliance(issue_id):
    conn = get_db()
    conn.execute('UPDATE compliance_issues SET resolved=1 WHERE id=?', (issue_id,))
    conn.execute('INSERT INTO activity_log (action,detail,user_name) VALUES (?,?,?)',
        ('Issue Resolved', f'Compliance issue {issue_id} marked resolved', 'Samiuela T.'))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ── USERS ──
@app.route('/api/users', methods=['GET'])
def get_users():
    conn = get_db()
    rows = conn.execute('SELECT * FROM system_users ORDER BY id').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ── DASHBOARD STATS ──
@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db()
    total    = conn.execute('SELECT COUNT(*) FROM workers').fetchone()[0]
    eligible = conn.execute("SELECT COUNT(*) FROM workers WHERE status='Eligible'").fetchone()[0]
    pending  = conn.execute("SELECT COUNT(*) FROM workers WHERE status='Pending'").fetchone()[0]
    flagged  = conn.execute("SELECT COUNT(*) FROM workers WHERE status='Non-Compliant'").fetchone()[0]
    islands  = conn.execute('SELECT island, COUNT(*) as cnt FROM workers GROUP BY island ORDER BY cnt DESC').fetchall()
    employers = conn.execute('SELECT id, name, quota, current FROM employers WHERE status="Active"').fetchall()
    logs     = conn.execute('SELECT * FROM activity_log ORDER BY id DESC LIMIT 5').fetchall()
    conn.close()
    return jsonify({
        'total': total, 'eligible': eligible, 'pending': pending, 'flagged': flagged,
        'islands': [dict(r) for r in islands],
        'employers': [dict(r) for r in employers],
        'logs': [dict(r) for r in logs],
    })

# ── ACTIVITY LOG ──
@app.route('/api/log', methods=['GET'])
def get_log():
    conn = get_db()
    rows = conn.execute('SELECT * FROM activity_log ORDER BY id DESC LIMIT 20').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# Initialize DB at module level so it runs under gunicorn too
init_db()

if __name__ == '__main__':
    pass  # init_db already called above
    print("\n" + "="*50)
    print("  IRD DATABASE SYSTEM — TONGA RSE UNIT")
    print("="*50)
    print("  Server running at: http://127.0.0.1:5000")
    print("  Open your browser and go to that address.")
    print("  Press CTRL+C to stop the server.")
    print("="*50 + "\n")
    app.run(debug=False, port=5000)

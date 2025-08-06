from flask import Flask, render_template, request, redirect, send_file
import sqlite3
from datetime import datetime
import pandas as pd
import os

app = Flask(__name__)

def init_db():
    with sqlite3.connect("data.db") as conn:
        cur = conn.cursor()
        cur.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                emp_id TEXT UNIQUE,
                rfid TEXT,
                email TEXT,
                department TEXT
            )
        ''')
        cur.execute('''
            CREATE TABLE IF NOT EXISTS food_shifts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shift TEXT,
                emp_id TEXT,
                rfid TEXT,
                created_at TEXT
            )
        ''')
        conn.commit()

@app.route('/')
def home():
    return render_template("add_employee.html")

@app.route('/log_shift')
def log_shift():
    return render_template("log_shift.html")

@app.route('/view_table')
def view_table():
    with sqlite3.connect("data.db") as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM employees")
        employees = cur.fetchall()

        shift_data = {}
        cur.execute("SELECT emp_id, shift FROM food_shifts")
        for emp_id, shift in cur.fetchall():
            if emp_id not in shift_data:
                shift_data[emp_id] = {'A': 'No', 'B': 'No'}
            shift_data[emp_id][shift] = 'Yes'

        table = []
        for emp in employees:
            emp_id = emp[2]
            table.append({
                'name': emp[1],
                'emp_id': emp_id,
                'department': emp[5],
                'shift_a': shift_data.get(emp_id, {}).get('A', 'No'),
                'shift_b': shift_data.get(emp_id, {}).get('B', 'No')
            })
    return render_template("view_table.html", employees=table)

@app.route('/add_employee', methods=['POST'])
def add_employee():
    name = request.form['name']
    emp_id = request.form['emp_id']
    rfid = request.form['rfid']
    email = request.form['email']
    department = request.form['department']

    with sqlite3.connect("data.db") as conn:
        cur = conn.cursor()
        cur.execute("INSERT OR IGNORE INTO employees (name, emp_id, rfid, email, department) VALUES (?, ?, ?, ?, ?)",
                    (name, emp_id, rfid, email, department))
        conn.commit()
    return redirect('/')

@app.route('/add_shift', methods=['POST'])
def add_shift():
    shift = request.form['shift']
    emp_id = request.form.get('emp_id') or ""
    rfid = request.form.get('rfid') or ""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with sqlite3.connect("data.db") as conn:
        cur = conn.cursor()
        if not emp_id:
            cur.execute("SELECT emp_id FROM employees WHERE rfid = ?", (rfid,))
            result = cur.fetchone()
            emp_id = result[0] if result else None

        if emp_id:
            cur.execute("INSERT INTO food_shifts (shift, emp_id, rfid, created_at) VALUES (?, ?, ?, ?)",
                        (shift, emp_id, rfid, created_at))
            conn.commit()
    return redirect('/log_shift')

@app.route('/export')
def export_excel():
    with sqlite3.connect("data.db") as conn:
        df = pd.read_sql_query('''
            SELECT e.name, e.emp_id, e.department,
                CASE WHEN fs1.shift = 'A' THEN 'Yes' ELSE 'No' END AS 'A',
                CASE WHEN fs2.shift = 'B' THEN 'Yes' ELSE 'No' END AS 'B'
            FROM employees e
            LEFT JOIN food_shifts fs1 ON fs1.emp_id = e.emp_id AND fs1.shift = 'A'
            LEFT JOIN food_shifts fs2 ON fs2.emp_id = e.emp_id AND fs2.shift = 'B'
            GROUP BY e.emp_id
        ''', conn)

    filename = "Export.xlsx"
    df.to_excel(filename, index=False)
    return send_file(filename, as_attachment=True)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)

import sqlite3
import datetime

DB_FILE = "users.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    # Add new timing columns
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            current_day INTEGER DEFAULT 1,
            joined_date TEXT,
            morning_time TEXT DEFAULT '09:00',
            day_time TEXT DEFAULT '14:00',
            evening_time TEXT DEFAULT '19:00'
        )
    ''')
    conn.commit()
    conn.close()

def add_user(user_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
    if cursor.fetchone() is None:
        joined_date = datetime.datetime.now().isoformat()
        cursor.execute('INSERT INTO users (user_id, current_day, joined_date) VALUES (?, ?, ?)',
                       (user_id, 1, joined_date))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def get_user(user_id):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_all_users():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def update_user_times(user_id, morning, day, evening):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE users 
        SET morning_time = ?, day_time = ?, evening_time = ?
        WHERE user_id = ?
    ''', (morning, day, evening, user_id))
    conn.commit()
    conn.close()

def increment_user_day(user_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET current_day = current_day + 1 WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

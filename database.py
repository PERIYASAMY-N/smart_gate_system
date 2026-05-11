import sqlite3

DB_PATH = 'bus_monitoring.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Feature 1 - buses table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS buses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bus_number TEXT NOT NULL,
            plate_number TEXT UNIQUE NOT NULL,
            driver_name TEXT NOT NULL,
            boarding_point TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Feature 5 - bus_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bus_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number TEXT NOT NULL,
            bus_number TEXT,
            driver_name TEXT,
            boarding_point TEXT,
            entry_time TIMESTAMP,
            exit_time TIMESTAMP,
            status TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")

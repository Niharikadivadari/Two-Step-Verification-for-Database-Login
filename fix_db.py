import mysql.connector
from mysql.connector import Error

# Database connection details (Same as your app.py)
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Rohith", # Your password
    "database": "auth_demo"
}

def fix_database():
    try:
        print("Connecting to database...")
        conn = mysql.connector.connect(**DB_CONFIG)
        if conn.is_connected():
            cursor = conn.cursor()
            
            # 1. Add full_name if missing
            cursor.execute("SHOW COLUMNS FROM users LIKE 'full_name'")
            if not cursor.fetchone():
                print("Adding column 'full_name'...")
                cursor.execute("ALTER TABLE users ADD COLUMN full_name VARCHAR(100) NOT NULL DEFAULT 'User' AFTER username")
            else:
                print("Column 'full_name' already exists.")
                
            # 2. Add email if missing
            cursor.execute("SHOW COLUMNS FROM users LIKE 'email'")
            if not cursor.fetchone():
                print("Adding column 'email'...")
                cursor.execute("ALTER TABLE users ADD COLUMN email VARCHAR(255) NOT NULL DEFAULT '' AFTER full_name")
            else:
                print("Column 'email' already exists.")
            
            conn.commit()
            print("[SUCCESS] Database structure is now up to date!")
                
            cursor.close()
            conn.close()

    except Error as e:
        print(f"[ERROR] Could not fix database: {e}")

if __name__ == "__main__":
    fix_database()

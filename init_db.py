import os
import pymysql
import bcrypt
from dotenv import load_dotenv

load_dotenv()

from app import create_app, db
from app.models import User

app = create_app()

def create_database():
    conn = pymysql.connect(host='localhost', user='root', password='root')
    cursor = conn.cursor()
    try:
        cursor.execute("CREATE DATABASE IF NOT EXISTS final_db")
        conn.commit()
        print("Database final_db verified/created successfully.")
    except Exception as e:
        print(f"Error creating database: {e}")
    finally:
        cursor.close()
        conn.close()

def init_tables_and_seed():
    with app.app_context():
        # Requirement: Use db.create_all()
        db.create_all()
        print("Tables verified/created successfully using SQLAlchemy.")
        
        # Admin setup
        admin = User.query.filter_by(role='admin').first()
        if not admin:
            admin_pw_hashed = bcrypt.hashpw('admin123'.encode('utf-8'), bcrypt.gensalt())
            admin_user = User(
                name='Admin Master',
                email='admin@quiz.com',
                password=admin_pw_hashed.decode('utf-8'),
                role='admin',
                status='active'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Default admin created (admin@quiz.com / admin123).")
        else:
            print("Admin already exists.")

if __name__ == '__main__':
    # Only try to create the database locally if no remote database is configured
    if not os.environ.get('DATABASE_URL') and not os.environ.get('MYSQL_ADDON_HOST'):
        create_database()
    init_tables_and_seed()

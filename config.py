import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-quiz-key-1234'
    
    # We use PyMySQL as the MySQL driver per requirements
    # Assuming local MySQL on port 3306, user 'root', password 'root'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:root@localhost/final_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

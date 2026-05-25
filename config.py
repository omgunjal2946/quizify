import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-quiz-key-1234'
    
    # Auto-detect Clever Cloud MySQL configuration
    if os.environ.get('MYSQL_ADDON_HOST'):
        cc_host = os.environ.get('MYSQL_ADDON_HOST')
        cc_user = os.environ.get('MYSQL_ADDON_USER')
        cc_pass = os.environ.get('MYSQL_ADDON_PASSWORD')
        cc_db = os.environ.get('MYSQL_ADDON_DB')
        cc_port = os.environ.get('MYSQL_ADDON_PORT', 3306)
        SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{cc_user}:{cc_pass}@{cc_host}:{cc_port}/{cc_db}"
    else:
        SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:root@localhost/final_db'
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False

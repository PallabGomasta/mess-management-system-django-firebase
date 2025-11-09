import os
import firebase_admin
from firebase_admin import credentials, db

# (project root)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICE_ACCOUNT_PATH = os.path.join(BASE_DIR, 'secrets', 'serviceAccountKey.json')


DATABASE_URL = 'https://mess-management-online-py-default-rtdb.asia-southeast1.firebasedatabase.app'

if not firebase_admin._apps:
    cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
    firebase_admin.initialize_app(cred, {
        'databaseURL': DATABASE_URL
    })

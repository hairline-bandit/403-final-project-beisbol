import pg8000
from dotenv import load_dotenv
import os
load_dotenv()

usern = os.getenv("USERN")
url = os.getenv("URL")
pas = os.getenv("PASS")
schema = "group20"

db = None
conn_info = {"user": usern, "password": pas, "host": url, "database": "csci403"}
try:
    db = pg8000.connect(**conn_info)
    del conn_info
    del pas
except BaseException as e:
    print(str(e))
    print("one")
    exit()

stmt = "SELECT set_config('search_path', %s, false)"
try:
    with db.cursor() as cursor:
        cursor.execute(stmt, (schema,))
except BaseException as e:
    print(str(e)) 
    print("two")  
    exit()


with db.cursor() as cursor:
    

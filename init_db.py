import sqlite3, os
DB=os.getenv('DATABASE_FILE','./valetlite.db')
SCHEMA=os.getenv('SCHEMA_FILE','./backend/schema.sql')
with sqlite3.connect(DB) as con:
    con.executescript(open(SCHEMA,'r').read())
print(f'Initialized {DB} using {SCHEMA}')

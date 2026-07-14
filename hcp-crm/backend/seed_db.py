import sqlite3

conn = sqlite3.connect("hcp.db")
cursor = conn.cursor()

with open("../database/seed.sql", "r") as f:
    sql_script = f.read()

cursor.executescript(sql_script)
conn.commit()
conn.close()

print("Seed data inserted successfully.")
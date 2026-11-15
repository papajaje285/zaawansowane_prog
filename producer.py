import sqlite3

con = sqlite3.connect("baza.db")
cur = con.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, status TEXT)")

for i in range(100):
    cur.execute("INSERT INTO tasks (status) VALUES (?)", ("pending",))

con.commit()
con.close()

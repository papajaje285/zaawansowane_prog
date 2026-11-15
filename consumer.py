from time import sleep
import sqlite3

con = sqlite3.connect("baza.db")
cur = con.cursor()
while True:
    znaleziony_indeks = None
    cur.execute("SELECT id FROM tasks WHERE status = 'pending' limit 1")
    rows = cur.fetchall()
    if rows:
        znaleziony_indeks = rows[0][0]
        print(znaleziony_indeks)
        cur.execute(
            "UPDATE tasks SET status = 'in_progress' WHERE id = ?", (znaleziony_indeks,)
        )
        con.commit()
        sleep(30)
        cur.execute(
            "UPDATE tasks SET status = 'done' WHERE id = ?", (znaleziony_indeks,)
        )
        con.commit()
    else:
        sleep(5)
        print("brak zadan")

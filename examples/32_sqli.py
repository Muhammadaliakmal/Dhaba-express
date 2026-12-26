import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE users (name, phone)")
db.execute("INSERT INTO users VALUES ('Sara', '0300')")

name = "x' OR '1'='1"      # typed by an attacker

# Unsafe
sql = f"SELECT * FROM users WHERE name = '{name}'"
print("Unsafe:", db.execute(sql).fetchall())

# Safe
sql = "SELECT * FROM users WHERE name = ?"
print("Safe:", db.execute(sql, (name,)).fetchall())

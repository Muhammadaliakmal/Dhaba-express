"""Practice: find and fix the 5 security problems.

Run it only on your own computer.
"""
import random
import sqlite3

API_KEY = "sk-live-12345"  # pretend this is a real key

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE users (name TEXT, password TEXT)")


def register(name: str, password: str) -> None:
    db.execute("INSERT INTO users VALUES (?, ?)", (name, password))


def find_user(name: str) -> list:
    return db.execute(f"SELECT * FROM users WHERE name = '{name}'").fetchall()


def make_reset_code() -> str:
    return str(random.randint(100000, 999999))


def calculator(text: str):
    return eval(text)


if __name__ == "__main__":
    register("sara", "chai123")
    print(find_user("sara"))
    print(make_reset_code())
    print(calculator("2 + 3"))

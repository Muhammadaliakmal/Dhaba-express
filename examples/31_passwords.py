import secrets
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ph = PasswordHasher()
saved = ph.hash("chai-lover-99")
print(saved[:30])

try:
    ph.verify(saved, "wrong-guess")
except VerifyMismatchError:
    print("Login failed")

token = secrets.token_urlsafe(16)    # a secret code

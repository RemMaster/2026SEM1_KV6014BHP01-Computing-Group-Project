import hashlib
import re
import secrets
from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError, InvalidHashError

HASHER = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, type=Type.ID)
DUMMY = HASHER.hash(secrets.token_urlsafe(24))

def digest(value):
    return hashlib.sha256(value.encode('utf8')).hexdigest()

def valid_password(value):
    return (12 <= len(value) <= 128 and any(c.islower() for c in value)
            and any(c.isupper() for c in value) and any(c.isdigit() for c in value)
            and any(not c.isalnum() and not c.isspace() for c in value))

def valid_email(value):
    return len(value) <= 254 and bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value))

def verify(encoded, password):
    try:
        return HASHER.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False

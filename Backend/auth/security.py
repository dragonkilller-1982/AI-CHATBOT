from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone
import jwt

from config import (
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

password_hash = PasswordHash.recommended()


# HASH PASSWORD
def hash_password(password):

    return password_hash.hash(password)


# VERIFY PASSWORD
def verify_password(password, hashed_password):

    return password_hash.verify(password, hashed_password)


# CREATE JWT TOKEN
def create_access_token(user_id):

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# VERIFY JWT TOKEN
def verify_token(token):

    return jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM]
    )
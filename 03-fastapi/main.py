import asyncio
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from itertools import count
from typing import Annotated

import httpx
import jwt
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field

app = FastAPI(title="User Service")
logger = logging.getLogger(__name__)
key = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
password_hash = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)
ids = count(1)


class UserData(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    age: int = Field(ge=0, le=130)


class User(UserData):
    id: int


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


users: dict[int, User] = {}
accounts: dict[str, str] = {}


def access_token(email: str):
    return {
        "access_token": jwt.encode(
            {
                "sub": email,
                "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
            },
            key,
            algorithm="HS256",
        ),
        "token_type": "bearer",
    }


def require_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    if credentials:
        try:
            claims = jwt.decode(
                credentials.credentials,
                key,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
            if claims["sub"] in accounts:
                return
        except jwt.InvalidTokenError:
            pass
    raise HTTPException(401, "Invalid or missing token", {"WWW-Authenticate": "Bearer"})


@app.post("/signup", status_code=201)
async def signup(data: Credentials):
    if data.email in accounts:
        raise HTTPException(409, "Account already exists")
    hashed = await asyncio.to_thread(password_hash.hash, data.password)
    if accounts.setdefault(data.email, hashed) != hashed:
        raise HTTPException(409, "Account already exists")
    return access_token(data.email)


@app.post("/login")
async def login(data: Credentials):
    stored = accounts.get(data.email)
    if stored is None or not await asyncio.to_thread(
        password_hash.verify, data.password, stored
    ):
        raise HTTPException(401, "Invalid credentials")
    return access_token(data.email)


def find_user(user_id: int) -> User:
    if user_id not in users:
        raise HTTPException(404, "User not found")
    return users[user_id]


@app.post("/users/", status_code=201)
async def create_user(data: UserData) -> User:
    user = User(id=next(ids), **data.model_dump())
    users[user.id] = user
    url = os.getenv("NOTIFICATION_URL", "http://127.0.0.1:8001/notify/")
    try:
        async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
            response = await client.post(
                url,
                json={
                    "user_id": user.id,
                    "email": user.email,
                    "message": f"Welcome, {user.name}!",
                },
            )
            response.raise_for_status()
    except httpx.HTTPError:
        logger.warning("Notification failed for user %s", user.id)
    return user


@app.get("/users/")
async def list_users(min_age: Annotated[int | None, Query(ge=0)] = None) -> list[User]:
    return [user for user in users.values() if min_age is None or user.age > min_age]


@app.get("/users/{user_id}")
async def get_user(user_id: int) -> User:
    return find_user(user_id)


@app.put("/users/{user_id}", dependencies=[Depends(require_token)])
async def update_user(user_id: int, data: UserData) -> User:
    find_user(user_id)
    user = User(id=user_id, **data.model_dump())
    users[user_id] = user
    return user


@app.delete("/users/{user_id}", dependencies=[Depends(require_token)])
async def delete_user(user_id: int):
    find_user(user_id)
    del users[user_id]
    return {"message": "User deleted"}


@app.get("/users/{user_id}/posts")
async def user_posts(user_id: int):
    find_user(user_id)
    url = os.getenv("POSTS_URL", "https://jsonplaceholder.typicode.com/posts")
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(url, params={"userId": user_id})
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, "Posts service returned an error") from exc
    except (httpx.RequestError, ValueError) as exc:
        raise HTTPException(
            502, "Posts service unavailable or invalid response"
        ) from exc

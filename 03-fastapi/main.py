import logging
import os
from itertools import count
from typing import Annotated

import httpx
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field

app = FastAPI(title="User Service")
logger = logging.getLogger(__name__)
ids = count(1)


class UserData(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    age: int = Field(ge=0, le=130)


class User(UserData):
    id: int


users: dict[int, User] = {}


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


@app.put("/users/{user_id}")
async def update_user(user_id: int, data: UserData) -> User:
    find_user(user_id)
    user = User(id=user_id, **data.model_dump())
    users[user_id] = user
    return user


@app.delete("/users/{user_id}")
async def delete_user(user_id: int):
    find_user(user_id)
    del users[user_id]
    return {"message": "User deleted"}

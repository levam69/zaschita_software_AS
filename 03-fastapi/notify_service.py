from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app_notify = FastAPI(title="Notification Service")


class Notification(BaseModel):
    user_id: int
    email: EmailStr
    message: str


@app_notify.post("/notify/")
async def send_notification(notification: Notification):
    print(f"Notification for user {notification.user_id}: {notification.message}")
    return {"status": "sent", "notification": notification.model_dump()}

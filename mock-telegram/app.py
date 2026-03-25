"""
Mock Telegram Bot API.
"""

import random

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Mock Telegram Bot API")

# Хранилище сообщений в памяти
messages_store: list[dict] = []


class SendMessageRequest(BaseModel):
    chat_id: str
    text: str


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/bot{token}/sendMessage")
async def send_message(token: str, request: SendMessageRequest):
    """
    Принимает сообщение и сохраняет в память.
    10% запросов возвращают 500 для имитации сбоя.
    """
    if random.random() < 0.1:
        raise HTTPException(status_code=500, detail="Simulated Telegram API failure")

    message = {
        "bot_token": token,
        "chat_id": request.chat_id,
        "text": request.text,
    }
    messages_store.append(message)
    return {"ok": True, "result": {"message_id": len(messages_store)}}


@app.get("/bot{token}/messages")
async def get_messages(token: str):
    """Возвращает все отправленные сообщения для отладки."""
    return [m for m in messages_store if m["bot_token"] == token]

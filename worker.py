import os
import requests
from celery import Celery
from database import SessionLocal
from models import PriceHistory

celery_app = Celery("worker", broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"))

@celery_app.task
def save_daily_prices():
    symbol = "bitcoin"
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={symbol}&vs_currencies=usd"
    response = requests.get(url)
    if response.status_code == 200:
        price = response.json().get(symbol, {}).get('usd', 0.0)
        db = SessionLocal()
        history = PriceHistory(symbol=symbol, price_usd=price)
        db.add(history)
        db.commit()
        db.close()
        return "Ceny zapisane"
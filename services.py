import httpx
import redis
import os

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client = redis.Redis.from_url(redis_url, decode_responses=True)

async def get_crypto_price(symbol: str) -> float:
    cache_key = f"price_{symbol}"
    cached_price = redis_client.get(cache_key)
    
    if cached_price:
        return float(cached_price)
        
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={symbol}&vs_currencies=usd"
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        if response.status_code == 429:
            raise Exception("Rate Limit exceeded")
            
        data = response.json()
        price = data.get(symbol, {}).get('usd', 0.0)
        
        if price > 0:
            redis_client.setex(cache_key, 300, price) # Cache na 5 min
        return price
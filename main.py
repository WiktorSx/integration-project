from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import engine, Base, get_db
import models, schemas, services
from sqlalchemy import func

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()

app = FastAPI(title="Crypto Aggregator", lifespan=lifespan)

@app.post("/assets/", response_model=schemas.AssetResponse)
def create_asset(asset: schemas.AssetCreate, db: Session = Depends(get_db)):
    db_asset = models.Asset(symbol=asset.symbol, amount=asset.amount)
    db.add(db_asset)
    db.commit()
    db.refresh(db_asset)
    return db_asset

@app.get("/assets/{asset_id}", response_model=schemas.AssetResponse)
async def read_asset(asset_id: int, db: Session = Depends(get_db)):
    asset = db.query(models.Asset).filter(models.Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Aktywo nie znalezione")
    try:
        current_price = await services.get_crypto_price(asset.symbol)
        asset.current_value_usd = current_price * asset.amount
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e))
    return asset

@app.get("/portfolio/{symbol}/total")
async def get_total_asset_value(symbol: str, db: Session = Depends(get_db)):
    total_amount = db.query(func.sum(models.Asset.amount)).filter(models.Asset.symbol == symbol).scalar()
    
    if not total_amount:
        return {
            "symbol": symbol,
            "total_amount": 0.0,
            "total_value_usd": 0.0
        }
        
    try:
        current_price = await services.get_crypto_price(symbol)
        total_value_usd = total_amount * current_price
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Błąd pobierania kursu: {str(e)}")
        
    return {
        "symbol": symbol,
        "total_amount": total_amount,
        "current_price_usd": current_price,
        "total_value_usd": total_value_usd
    }
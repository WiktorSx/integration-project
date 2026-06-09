import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch

from main import app
from database import Base, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_database.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def test_api_is_running():
    """Test sprawdza, czy dokumentacja i sam serwer wstają poprawnie."""
    response = client.get("/docs")
    assert response.status_code == 200

def test_create_asset():
    """Test zapisu do bazy danych (CRUD - Create)."""
    response = client.post(
        "/assets/",
        json={"symbol": "ethereum", "amount": 2.5}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "ethereum"
    assert data["amount"] == 2.5
    assert "id" in data

@patch("services.get_crypto_price")
def test_read_asset_with_mocked_api(mock_get_price):
    """
    Test pobierania danych i logiki biznesowej z użyciem atrapy (Mock).
    @patch "podmienia" naszą funkcję łączącą się z CoinGecko na sztuczną.
    """
    mock_get_price.return_value = 3000.0

    post_response = client.post(
        "/assets/", 
        json={"symbol": "ethereum", "amount": 2.0}
    )
    asset_id = post_response.json()["id"]

    response = client.get(f"/assets/{asset_id}")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["symbol"] == "ethereum"
    assert data["current_value_usd"] == 6000.0
    
    mock_get_price.assert_called_once_with("ethereum")

def test_read_asset_not_found():
    """Test obsługi błędów - pobranie nieistniejącego rekordu."""
    response = client.get("/assets/99999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Aktywo nie znalezione"}
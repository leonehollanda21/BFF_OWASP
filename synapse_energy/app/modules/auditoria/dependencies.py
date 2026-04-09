from sqlalchemy.orm import Session
from app.core.database import SessionLocal


def get_db() -> Session:
    """Dependência para obter sessão do banco."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


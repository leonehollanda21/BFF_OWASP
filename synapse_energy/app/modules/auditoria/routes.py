from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List

from app.modules.auditoria.schemas import AuditoriaResponse, AuditoriaCreate
from app.modules.auditoria.repository import AuditoriaRepository
from app.modules.auditoria.dependencies import get_db

router = APIRouter(prefix="/api/auditorias", tags=["auditoria"])


@router.get("/", response_model=List[AuditoriaResponse])
def list_auditorias(db: Session = Depends(get_db)):
    """Lista todas as entradas de auditoria."""
    return db.query(AuditoriaRepository).all()


@router.get("/{auditoria_id}", response_model=AuditoriaResponse)
def get_auditoria(auditoria_id: int, db: Session = Depends(get_db)):
    """Obtém uma entrada de auditoria específica."""
    return AuditoriaRepository.get_auditoria_by_id(db, auditoria_id)


@router.get("/entidade/{entidade}/{id_entidade}")
def get_auditoria_by_entidade(entidade: str, id_entidade: int, db: Session = Depends(get_db)):
    """Obtém histórico de auditoria para uma entidade específica."""
    return AuditoriaRepository.get_auditoria_by_entidade(db, entidade, id_entidade)


@router.get("/usuario/{usuario_id}")
def get_auditoria_by_usuario(usuario_id: int, db: Session = Depends(get_db)):
    """Obtém todas as ações executadas por um usuário."""
    return AuditoriaRepository.get_auditoria_by_usuario(db, usuario_id)


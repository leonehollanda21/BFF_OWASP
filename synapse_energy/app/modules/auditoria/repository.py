from sqlalchemy.orm import Session
from app.modules.auditoria.models import AuditoriaModel
from app.modules.auditoria.schemas import AuditoriaCreate
from datetime import datetime
from typing import Optional


class AuditoriaRepository:
    """Repository para operações de auditoria."""

    @staticmethod
    def create_auditoria(db: Session, auditoria: AuditoriaCreate) -> AuditoriaModel:
        db_auditoria = AuditoriaModel(**auditoria.dict())
        db.add(db_auditoria)
        db.commit()
        db.refresh(db_auditoria)
        return db_auditoria

    @staticmethod
    def get_auditoria_by_id(db: Session, auditoria_id: int) -> Optional[AuditoriaModel]:
        return db.query(AuditoriaModel).filter(AuditoriaModel.id == auditoria_id).first()

    @staticmethod
    def get_auditoria_by_entidade(db: Session, entidade: str, id_entidade: int):
        return db.query(AuditoriaModel).filter(
            AuditoriaModel.entidade == entidade,
            AuditoriaModel.id_entidade == id_entidade
        ).all()

    @staticmethod
    def get_auditoria_by_usuario(db: Session, usuario_id: int):
        return db.query(AuditoriaModel).filter(AuditoriaModel.usuario_id == usuario_id).all()

    @staticmethod
    def get_auditoria_by_data_range(db: Session, data_inicio: datetime, data_fim: datetime):
        return db.query(AuditoriaModel).filter(
            AuditoriaModel.data_acao >= data_inicio,
            AuditoriaModel.data_acao <= data_fim
        ).all()


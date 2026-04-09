from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, Enum as SAEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class AlertaModel(Base):
    """
    Notificações automáticas do sistema.
    Conforme RF1.5 - Alertas Automáticos com Categorização
    Tipos: Vencimento/Desvio/Regulatorio
    """
    __tablename__ = "alertas"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String, nullable=False)
    mensagem = Column(String, nullable=False)
    tipo = Column(String, nullable=False)  # Vencimento/Desvio/Regulatorio
    lido = Column(Boolean, default=False)
    data_criacao = Column(DateTime, default=datetime.utcnow, index=True)

    contrato_id = Column(Integer, ForeignKey("contratos.id"), nullable=False)

    # Relacionamentos
    contrato = relationship("ContratoModel", back_populates="alertas")

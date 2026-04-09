from sqlalchemy import Column, Integer, ForeignKey, Float, Index
from sqlalchemy.orm import relationship
from app.core.database import Base


class ContratoVolumeModel(Base):
    """
    Sazonalização mensal de contratos ACL.
    Conforme RF1.1 - Sazonalização de Volume Mensal
    Vinculado a contratos ACL para detalhe mensal/anual.
    """
    __tablename__ = "contratos_volumes"

    id = Column(Integer, primary_key=True, index=True)
    contrato_id = Column(Integer, ForeignKey("contratos.id"), nullable=False)
    ano = Column(Integer, nullable=False)
    mes = Column(Integer, nullable=False)
    volume_mwh = Column(Float, nullable=False)
    percentual_sazonalizacao = Column(Float)  # % aplicado neste mês

    # Relacionamentos
    contrato = relationship("ContratoModel", back_populates="volumes_mensais")

    # Índice composto para otimizar buscas
    __table_args__ = (
        Index('idx_contrato_volume_ano_mes', 'contrato_id', 'ano', 'mes'),
    )

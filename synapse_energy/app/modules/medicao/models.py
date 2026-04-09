from sqlalchemy import Column, Integer, DateTime, Float, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.core.database import Base


class MedicaoModel(Base):
    """
    Registro de dados de consumo e demanda.
    Conforme RF2.1 - Importação e Validação de Medições
    Inclui: consumo ponta/fora ponta, demanda medida, PLD horário
    """
    __tablename__ = "medicoes"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    consumo_ponta_kwh = Column(Float, nullable=False)
    consumo_fora_ponta_kwh = Column(Float, nullable=False)
    demanda_medida_kw = Column(Float, nullable=False)
    pld_hora = Column(Float, nullable=True)  # Preço de Liquidação das Diferenças em R$/MWh

    unidade_id = Column(Integer, ForeignKey("unidades_consumidoras.id"), nullable=False)

    # Relacionamentos
    unidade = relationship("UnidadeConsumidoraModel", back_populates="medicoes")

    # Índice composto para otimizar buscas por período
    __table_args__ = (
        Index('idx_medicao_unidade_timestamp', 'unidade_id', 'timestamp'),
    )


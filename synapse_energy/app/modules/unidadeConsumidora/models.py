from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class UnidadeConsumidoraModel(Base):
    """
    Unidade física de consumo de energia.
    Conforme Dicionário de Dados - RF2.x
    """
    __tablename__ = "unidades_consumidoras"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False, index=True)
    codigo_ccee = Column(String, unique=True, nullable=False, index=True)
    endereco = Column(String)
    tensao_fornecimento = Column(Float)  # em kV
    data_criacao = Column(DateTime, default=datetime.utcnow)

    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)

    # Relacionamentos
    empresa = relationship("EmpresaModel", back_populates="unidades_consumidoras")
    medicoes = relationship("MedicaoModel", back_populates="unidade", cascade="all, delete-orphan")
    contratos = relationship("ContratoModel", back_populates="unidade")
    simulacoes = relationship("SimulacaoModel", back_populates="unidade")

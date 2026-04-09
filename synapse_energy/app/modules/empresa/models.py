from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base


class EmpresaModel(Base):
    """
    Entidade central representando a organização.
    Conforme RF1.x - Gerenciamento de Contratos e Empresas
    """
    __tablename__ = "empresas"

    id = Column(Integer, primary_key=True, index=True)
    razao_social = Column(String, nullable=False, index=True)
    cnpj = Column(String, unique=True, nullable=False, index=True)
    setor_atuacao = Column(String)
    data_criacao = Column(DateTime, default=datetime.utcnow)

    # Relacionamentos
    usuarios = relationship("UsuarioModel", back_populates="empresa", cascade="all, delete-orphan")
    unidades_consumidoras = relationship("UnidadeConsumidoraModel", back_populates="empresa", cascade="all, delete-orphan")
    fornecedores = relationship("FornecedorModel", back_populates="empresa", cascade="all, delete-orphan")

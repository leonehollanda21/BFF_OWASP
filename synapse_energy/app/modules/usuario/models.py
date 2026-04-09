from sqlalchemy import Column, Integer, String, ForeignKey, Enum as SAEnum, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.modules.usuario.enums import PerfilEnum


class UsuarioModel(Base):
    """
    Perfis de acesso ao sistema.
    Conforme RF4.1-4.3 - Controle de Acesso e Auditoria
    Perfis: Admin/Analista/Gestor/Fornecedor
    """
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    senha_hash = Column(String, nullable=False)
    perfil = Column(SAEnum(PerfilEnum), nullable=False)
    ativo = Column(Boolean, default=True)
    data_criacao = Column(DateTime, default=datetime.utcnow)
    ultimo_acesso = Column(DateTime, nullable=True)

    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)

    # Relacionamentos
    empresa = relationship("EmpresaModel", back_populates="usuarios")
    rfqs_criadas = relationship("PedidoCotacaoModel", back_populates="usuario_criador")
    simulacoes = relationship("SimulacaoModel", back_populates="usuario")

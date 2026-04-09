from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class AuditoriaModel(Base):
    """
    Logs imutáveis de auditoria.
    Conforme RF5.2 - Manutenção de Logs de Auditoria para Compliance
    Registra: timestamps, usuários responsáveis, ações executadas (criação/edição/exclusão)
    para rastreamento total e mitigação de litígios.
    """
    __tablename__ = "auditorias"

    id = Column(Integer, primary_key=True, index=True)

    # Identificação da ação
    entidade = Column(String, nullable=False, index=True)  # Ex: Contrato, Proposta, Medicao
    tipo_acao = Column(String, nullable=False)  # Criação/Edição/Exclusão/Visualização
    id_entidade = Column(Integer, nullable=False)

    # Detalhes
    descricao = Column(Text)
    valores_anterior = Column(Text)  # JSON com valores antes da alteração
    valores_novo = Column(Text)  # JSON com valores após alteração

    # Rastreamento
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    data_acao = Column(DateTime, default=datetime.utcnow, index=True)
    endereco_ip = Column(String)

    # Relacionamentos
    usuario = relationship("UsuarioModel")


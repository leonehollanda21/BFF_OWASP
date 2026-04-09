from sqlalchemy import Column, Integer, String, Date, Float, ForeignKey, Enum as SAEnum, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.modules.pedidoCotacao.enums import StatusRFQEnum


class PedidoCotacaoModel(Base):
    """
    Solicitações de cotação (RFQs) para fornecedores.
    Conforme RF3.1 - Criação de RFQs com Publicação Automática
    Atributos: titulo, periodo suprimento, volume, requisitos técnicos,
    prazo resposta, status
    """
    __tablename__ = "pedidos_cotacao"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String, nullable=False, index=True)
    data_inicio_suprimento = Column(Date, nullable=False)
    data_fim_suprimento = Column(Date, nullable=False)
    volume_desejado = Column(Float, nullable=False)  # MWh
    requisitos_tecnicos = Column(Text)
    prazo_resposta = Column(Date, nullable=False)
    status = Column(SAEnum(StatusRFQEnum), default=StatusRFQEnum.ABERTA, index=True)
    data_criacao = Column(DateTime, default=datetime.utcnow)

    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    unidade_id = Column(Integer, ForeignKey("unidades_consumidoras.id"), nullable=True)

    # Relacionamentos
    usuario_criador = relationship("UsuarioModel", back_populates="rfqs_criadas")
    propostas = relationship("PropostaModel", back_populates="pedido_cotacao", cascade="all, delete-orphan")
    simulacoes = relationship("SimulacaoModel", back_populates="pedido_cotacao", cascade="all, delete-orphan")

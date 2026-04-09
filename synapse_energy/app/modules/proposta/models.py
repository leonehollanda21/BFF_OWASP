from sqlalchemy import Column, Integer, String, Date, Float, ForeignKey, Text, Enum as SAEnum, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class PropostaModel(Base):
    """
    Respostas de fornecedores a RFQs.
    Conforme RF3.2 - Portal para Envio de Propostas
    Atributos: precoOfertadoMWh, condicoesPagamento, validadeProposta,
    anexoPropostaPDF, status (Enviada/EmAnalise/Aceita/Rejeitada)
    """
    __tablename__ = "propostas"

    id = Column(Integer, primary_key=True, index=True)
    preco_ofertado_mwh = Column(Float, nullable=False)  # R$/MWh
    condicoes_pagamento = Column(Text)
    validade_proposta = Column(Date, nullable=False)
    anexo_proposta_pdf = Column(String)  # Caminho/URL do arquivo PDF
    status = Column(String, default="Enviada")  # Enviada/EmAnalise/Aceita/Rejeitada
    data_criacao = Column(DateTime, default=datetime.utcnow)
    observacoes = Column(Text)

    fornecedor_id = Column(Integer, ForeignKey("fornecedores.id"), nullable=False)
    pedido_cotacao_id = Column(Integer, ForeignKey("pedidos_cotacao.id"), nullable=False)

    # Relacionamentos
    fornecedor = relationship("FornecedorModel", back_populates="propostas")
    pedido_cotacao = relationship("PedidoCotacaoModel", back_populates="propostas")

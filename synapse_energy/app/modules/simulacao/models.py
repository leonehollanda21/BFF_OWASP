from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class SimulacaoModel(Base):
    """
    Cenários econômicos (what-if analysis).
    Conforme RF3.4 - Simulação de Cenários com Parâmetros Editáveis
    Aplica propostas sobre histórico real projetando custos/economia.
    Inclui: nomeCenario, economiaProjetada, custoTotalProjetado, parametrosUtilizados (JSON)
    """
    __tablename__ = "simulacoes"

    id = Column(Integer, primary_key=True, index=True)
    nome_cenario = Column(String, nullable=False, index=True)
    descricao = Column(Text)
    data_criacao = Column(DateTime, default=datetime.utcnow)

    # Campos financeiros
    economia_projetada = Column(Float)  # R$ projetado de economia
    custo_total_projetado = Column(Float)  # R$ custo total projetado

    # Período de simulação
    periodo_inicio = Column(DateTime)
    periodo_fim = Column(DateTime)

    # Parâmetros JSON editáveis para simulação
    # Ex: {"inflacao_anual": 0.08, "pld_variacao": 0.1, "taxa_desconto": 0.05}
    parametros_utilizados = Column(JSON)

    # Relacionamentos
    pedido_cotacao_id = Column(Integer, ForeignKey("pedidos_cotacao.id"), nullable=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    unidade_id = Column(Integer, ForeignKey("unidades_consumidoras.id"), nullable=False)

    pedido_cotacao = relationship("PedidoCotacaoModel", back_populates="simulacoes")
    usuario = relationship("UsuarioModel", back_populates="simulacoes")
    unidade = relationship("UnidadeConsumidoraModel", back_populates="simulacoes")

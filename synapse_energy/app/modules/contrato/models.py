from sqlalchemy import Column, Integer, String, Date, ForeignKey, Enum as SAEnum, DateTime, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.modules.contrato.enums import StatusContratoEnum


class ContratoModel(Base):
    """
    Superclasse para contratos de energia (ACL e CUSD).
    Conforme RF1.1-1.2 - Registro de Contratos ACL e CUSD
    Subclasses: ContratoACLModel, ContratoCUSDModel
    """
    __tablename__ = "contratos"

    id = Column(Integer, primary_key=True, index=True)
    data_inicio = Column(Date, nullable=False)
    data_fim = Column(Date, nullable=False)
    data_assinatura = Column(Date)
    status = Column(SAEnum(StatusContratoEnum), default=StatusContratoEnum.RASCUNHO, index=True)
    tipo_contrato = Column(String)
    data_criacao = Column(DateTime, default=datetime.utcnow)

    unidade_id = Column(Integer, ForeignKey("unidades_consumidoras.id"), nullable=False)
    fornecedor_id = Column(Integer, ForeignKey("fornecedores.id"), nullable=False)

    # Relacionamentos
    unidade = relationship("UnidadeConsumidoraModel", back_populates="contratos")
    fornecedor = relationship("FornecedorModel", back_populates="contratos")
    documentos = relationship("DocumentoModel", back_populates="contrato", cascade="all, delete-orphan")
    volumes_mensais = relationship("ContratoVolumeModel", back_populates="contrato", cascade="all, delete-orphan")
    alertas = relationship("AlertaModel", back_populates="contrato", cascade="all, delete-orphan")

    __mapper_args__ = {
        'polymorphic_identity': 'contrato',
        'polymorphic_on': tipo_contrato
    }
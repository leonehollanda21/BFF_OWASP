from sqlalchemy import Column, Integer, String, ForeignKey, Enum as SAEnum, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base
from app.modules.fornecedor.enums import TipoFornecedorEnum


class FornecedorModel(Base):
    """
    Entidades externas (comercializadoras/distribuidoras).
    Conforme RF1.4 - Cadastro de Fornecedores com Validação
    Atributos: razaoSocial, cnpj, tipo, contatoNome, contatoEmail,
    contatoTelefone, statusHomologacao
    """
    __tablename__ = "fornecedores"

    id = Column(Integer, primary_key=True, index=True)
    razao_social = Column(String, nullable=False, index=True)
    cnpj = Column(String, unique=True, nullable=False, index=True)
    tipo = Column(SAEnum(TipoFornecedorEnum), nullable=False)
    contato_nome = Column(String)
    contato_email = Column(String)
    contato_telefone = Column(String)
    status_homologacao = Column(String, default="Pendente")  # Pendente/Aprovado/Reprovado
    data_criacao = Column(DateTime, default=datetime.utcnow)

    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)

    # Relacionamentos
    empresa = relationship("EmpresaModel", back_populates="fornecedores")
    contratos = relationship("ContratoModel", back_populates="fornecedor")
    propostas = relationship("PropostaModel", back_populates="fornecedor")

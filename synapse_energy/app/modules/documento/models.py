from sqlalchemy import Column, Integer, String, Date, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base


class DocumentoModel(Base):
    """
    Arquivos anexados a contratos.
    Conforme RF1.3 - Upload e Armazenamento Seguro de Documentos
    Atributos: nomeArquivo, caminhoURL, dataUpload, tipoDocumento
    """
    __tablename__ = "documentos"

    id = Column(Integer, primary_key=True, index=True)
    nome_arquivo = Column(String, nullable=False)
    caminho_url = Column(String, nullable=False)
    tipo_documento = Column(String)  # Ex: Contrato PDF, Aditivo, etc
    data_upload = Column(DateTime, default=datetime.utcnow)

    contrato_id = Column(Integer, ForeignKey("contratos.id"), nullable=False)

    # Relacionamentos
    contrato = relationship("ContratoModel", back_populates="documentos")

"""
Schemas Pydantic para Documentos - RF1.3
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class DocumentoCreate(BaseModel):
    """Schema para criar documento"""
    contrato_id: int
    nome_arquivo: str
    tipo_documento: str = "Contrato PDF"


class DocumentoResponse(BaseModel):
    """Schema para retornar documento"""
    id: int
    nome_arquivo: str
    caminho_url: str
    tipo_documento: str
    contrato_id: int
    data_upload: Optional[datetime] = None

    class Config:
        from_attributes = True


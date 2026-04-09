from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class AuditoriaBase(BaseModel):
    entidade: str
    tipo_acao: str
    id_entidade: int
    descricao: Optional[str] = None


class AuditoriaCreate(AuditoriaBase):
    usuario_id: int
    valores_anterior: Optional[str] = None
    valores_novo: Optional[str] = None
    endereco_ip: Optional[str] = None


class AuditoriaResponse(AuditoriaBase):
    id: int
    usuario_id: int
    data_acao: datetime
    endereco_ip: Optional[str] = None
    valores_anterior: Optional[str] = None
    valores_novo: Optional[str] = None

    class Config:
        from_attributes = True


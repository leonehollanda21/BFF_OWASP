"""
Schemas Pydantic para Alertas - RF1.5
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class AlertaCreate(BaseModel):
    """Schema para criar alerta"""
    contrato_id: int
    titulo: str
    mensagem: str
    tipo: str = Field(..., description="Vencimento, Desvio ou Regulatorio")


class AlertaResponse(BaseModel):
    """Schema para retornar alerta"""
    id: int
    contrato_id: int
    titulo: str
    mensagem: str
    tipo: str
    lido: bool = False
    data_criacao: Optional[datetime] = None

    class Config:
        from_attributes = True


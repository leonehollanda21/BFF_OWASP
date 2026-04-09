"""
Schemas Pydantic para Contratos CUSD - RF1.2
"""

from pydantic import BaseModel, Field, validator
from datetime import date
from typing import Optional


class ContratoCUSDCreate(BaseModel):
    """Schema para criar contrato CUSD"""
    unidade_id: int
    fornecedor_id: int
    data_inicio: date
    data_fim: date
    demanda_ponta_kw: float = Field(..., gt=0)
    demanda_fora_ponta_kw: float = Field(..., gt=0)
    subgrupo_tarifario: str
    tarifa_fio_ponta: float = Field(..., gt=0)
    tarifa_fio_fora_ponta: float = Field(..., gt=0)
    tensao_fornecimento: float = Field(..., gt=0)


class ContratoCUSDResponse(BaseModel):
    """Schema para retornar contrato CUSD"""
    id: int
    unidade_id: int
    fornecedor_id: int
    data_inicio: date
    data_fim: date
    demanda_ponta_kw: float
    demanda_fora_ponta_kw: float
    subgrupo_tarifario: str
    tarifa_fio_ponta: float
    tarifa_fio_fora_ponta: float
    tensao_fornecimento: float
    tarifa_cde_ponta: Optional[float] = None
    tarifa_cde_fora_ponta: Optional[float] = None
    tarifa_ess: Optional[float] = None
    status: str

    class Config:
        from_attributes = True


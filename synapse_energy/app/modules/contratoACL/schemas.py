"""
Schemas Pydantic para Contratos ACL - RF1.1
Validação de input/output dos endpoints
"""

from pydantic import BaseModel, Field, validator
from datetime import date
from typing import Optional


class ContratoACLCreate(BaseModel):
    """Schema para criar contrato ACL"""
    unidade_id: int
    fornecedor_id: int
    data_inicio: date
    data_fim: date
    volume_mensal_mwh: float = Field(..., gt=0, le=500, description="Volume em MWh")
    preco_mwh: float = Field(..., gt=0, description="Preço em R$/MWh")
    flexibilidade_min: float = Field(..., ge=0, le=1, description="Mínimo em %")
    flexibilidade_max: float = Field(..., ge=0, le=1, description="Máximo em %")
    fonte_energia: str = Field(..., description="Convencional/Incentivada/Renovável")
    indexador_reajuste: str = Field(..., description="IPCA/IGPM")
    sazonalizacao_q1: float = Field(..., ge=0, le=1, description="Q1 em %")
    sazonalizacao_q2: float = Field(..., ge=0, le=1, description="Q2 em %")
    sazonalizacao_q3: float = Field(..., ge=0, le=1, description="Q3 em %")
    sazonalizacao_q4: float = Field(..., ge=0, le=1, description="Q4 em %")

    @validator('data_fim')
    def data_fim_deve_ser_maior_que_inicio(cls, v, values):
        if 'data_inicio' in values and v <= values['data_inicio']:
            raise ValueError('data_fim deve ser maior que data_inicio')
        return v

    @validator('flexibilidade_max')
    def flex_max_deve_ser_maior_que_min(cls, v, values):
        if 'flexibilidade_min' in values and v < values['flexibilidade_min']:
            raise ValueError('flexibilidade_max deve ser >= flexibilidade_min')
        return v

    class Config:
        schema_extra = {
            "example": {
                "unidade_id": 1,
                "fornecedor_id": 1,
                "data_inicio": "2024-01-01",
                "data_fim": "2024-12-31",
                "volume_mensal_mwh": 100.0,
                "preco_mwh": 250.50,
                "flexibilidade_min": 0.90,
                "flexibilidade_max": 1.10,
                "fonte_energia": "Renovável",
                "indexador_reajuste": "IPCA",
                "sazonalizacao_q1": 0.24,
                "sazonalizacao_q2": 0.26,
                "sazonalizacao_q3": 0.25,
                "sazonalizacao_q4": 0.25
            }
        }


class ContratoACLUpdate(BaseModel):
    """Schema para atualizar contrato ACL"""
    volume_mensal_mwh: Optional[float] = Field(None, gt=0, le=500)
    preco_mwh: Optional[float] = Field(None, gt=0)
    flexibilidade_min: Optional[float] = Field(None, ge=0, le=1)
    flexibilidade_max: Optional[float] = Field(None, ge=0, le=1)
    fonte_energia: Optional[str] = None
    indexador_reajuste: Optional[str] = None
    sazonalizacao_q1: Optional[float] = Field(None, ge=0, le=1)
    sazonalizacao_q2: Optional[float] = Field(None, ge=0, le=1)
    sazonalizacao_q3: Optional[float] = Field(None, ge=0, le=1)
    sazonalizacao_q4: Optional[float] = Field(None, ge=0, le=1)

    class Config:
        schema_extra = {
            "example": {
                "volume_mensal_mwh": 110.0,
                "preco_mwh": 255.00
            }
        }


class ContratoACLResponse(BaseModel):
    """Schema para retornar contrato ACL"""
    id: int
    unidade_id: int
    fornecedor_id: int
    data_inicio: date
    data_fim: date
    data_assinatura: Optional[date] = None
    volume_mensal_mwh: float
    preco_mwh: float
    flexibilidade_min: float
    flexibilidade_max: float
    fonte_energia: str
    indexador_reajuste: str
    sazonalizacao_q1: float
    sazonalizacao_q2: float
    sazonalizacao_q3: float
    sazonalizacao_q4: float
    status: str

    class Config:
        from_attributes = True


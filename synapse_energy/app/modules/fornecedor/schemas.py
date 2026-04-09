"""
Schemas Pydantic para Fornecedores - RF1.4
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from app.modules.fornecedor.enums import TipoFornecedorEnum

class FornecedorBase(BaseModel):
    razao_social: str
    cnpj: str
    tipo: TipoFornecedorEnum
    contato_nome: Optional[str] = None
    contato_email: Optional[EmailStr] = None
    contato_telefone: Optional[str] = None

class FornecedorCreate(FornecedorBase):
    """Schema para criar fornecedor"""
    empresa_id: int

class FornecedorUpdate(BaseModel):
    razao_social: Optional[str] = None
    tipo: Optional[TipoFornecedorEnum] = None
    contato_nome: Optional[str] = None
    contato_email: Optional[EmailStr] = None

class FornecedorResponse(FornecedorBase):
    """Schema para retornar fornecedor"""
    id: int
    empresa_id: int
    status_homologacao: str

    class Config:
        from_attributes = True
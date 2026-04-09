from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.core.database import SessionLocal
from app.modules.fornecedor.models import FornecedorModel
from app.modules.fornecedor.schemas import FornecedorCreate, FornecedorResponse
from app.modules.fornecedor.service import FornecedorService
from app.core.security import get_current_user

router = APIRouter(prefix="/api/fornecedores", tags=["Fornecedores (RF1.4)"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/", response_model=FornecedorResponse, status_code=status.HTTP_201_CREATED)
def criar_fornecedor(
    fornecedor: FornecedorCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Cadastro de Fornecedor: Registra quem vende a energia (Distribuidora ou Comercializadora)."""
    try:
        novo_fornecedor, warnings = FornecedorService.criar_fornecedor(
            db=db,
            empresa_id=fornecedor.empresa_id,
            razao_social=fornecedor.razao_social,
            cnpj=fornecedor.cnpj,
            tipo=fornecedor.tipo.value,  # Converte enum para string
            contato_nome=fornecedor.contato_nome,
            contato_email=fornecedor.contato_email,
            contato_telefone=fornecedor.contato_telefone,
            usuario_id=current_user.id
        )
        return novo_fornecedor
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[FornecedorResponse])
def listar_fornecedores(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Listagem de Fornecedores: Exibe os parceiros comerciais disponíveis."""
    fornecedores = db.query(FornecedorModel).offset(skip).limit(limit).all()
    return fornecedores

@router.get("/{fornecedor_id}", response_model=FornecedorResponse)
def obter_fornecedor(fornecedor_id: int, db: Session = Depends(get_db)):
    """Obtém detalhes de um fornecedor específico."""
    fornecedor = db.query(FornecedorModel).filter(FornecedorModel.id == fornecedor_id).first()
    if not fornecedor:
        raise HTTPException(status_code=404, detail="Fornecedor não encontrado")
    return fornecedor

@router.post("/{fornecedor_id}/homologar", response_model=FornecedorResponse)
def homologar_fornecedor(
    fornecedor_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Aprova um fornecedor para enviar propostas."""
    fornecedor = db.query(FornecedorModel).filter(FornecedorModel.id == fornecedor_id).first()
    if not fornecedor:
        raise HTTPException(status_code=404, detail="Fornecedor não encontrado")

    fornecedor = FornecedorService.homologar_fornecedor(
        db=db,
        fornecedor_id=fornecedor_id,
        usuario_id=current_user.id
    )
    return fornecedor

@router.post("/{fornecedor_id}/rejeitar", response_model=FornecedorResponse)
def rejeitar_fornecedor(
    fornecedor_id: int,
    motivo: str = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Rejeita um fornecedor."""
    fornecedor = FornecedorService.rejeitar_fornecedor(
        db=db,
        fornecedor_id=fornecedor_id,
        motivo=motivo,
        usuario_id=current_user.id
    )
    return fornecedor


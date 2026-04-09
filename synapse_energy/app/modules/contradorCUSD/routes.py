"""
Routes para Contratos CUSD - RF1.2
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import SessionLocal
from app.modules.contradorCUSD.models import ContratoCUSDModel
from app.modules.contradorCUSD.service import ContratoCUSDService
from app.modules.contradorCUSD.schemas import ContratoCUSDCreate, ContratoCUSDResponse
from app.core.security import get_current_user


router = APIRouter(prefix="/api/contratos-cusd", tags=["contratos-cusd"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=ContratoCUSDResponse, status_code=status.HTTP_201_CREATED)
def criar_contrato_cusd(
    contrato: ContratoCUSDCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Cria novo contrato CUSD"""
    try:
        novo_contrato, warnings = ContratoCUSDService.criar_contrato_cusd(
            db=db,
            unidade_id=contrato.unidade_id,
            fornecedor_id=contrato.fornecedor_id,
            data_inicio=contrato.data_inicio,
            data_fim=contrato.data_fim,
            demanda_ponta_kw=contrato.demanda_ponta_kw,
            demanda_fora_ponta_kw=contrato.demanda_fora_ponta_kw,
            subgrupo_tarifario=contrato.subgrupo_tarifario,
            tarifa_fio_ponta=contrato.tarifa_fio_ponta,
            tarifa_fio_fora_ponta=contrato.tarifa_fio_fora_ponta,
            tensao_fornecimento=contrato.tensao_fornecimento,
            usuario_id=current_user.id
        )
        return novo_contrato
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[ContratoCUSDResponse])
def listar_contratos_cusd(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Lista contratos CUSD"""
    return db.query(ContratoCUSDModel).offset(skip).limit(limit).all()


@router.get("/{contrato_id}", response_model=ContratoCUSDResponse)
def obter_contrato_cusd(contrato_id: int, db: Session = Depends(get_db)):
    """Obtém contrato CUSD"""
    contrato = db.query(ContratoCUSDModel).filter(ContratoCUSDModel.id == contrato_id).first()
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato não encontrado")
    return contrato


@router.post("/validar/subgrupo")
def validar_subgrupo(subgrupo: str):
    """Valida subgrupo tarifário"""
    valido, msg = ContratoCUSDService.validar_subgrupo(subgrupo)
    return {"valido": valido, "mensagem": msg, "subgrupos_validos": ContratoCUSDService.SUBGRUPOS_VALIDOS}


@router.post("/calcular-encargos")
def calcular_encargos(subgrupo: str, demanda_ponta_kw: float, demanda_fora_ponta_kw: float):
    """Calcula encargos ANEEL"""
    return ContratoCUSDService.calcular_encargos_aneel(subgrupo, demanda_ponta_kw, demanda_fora_ponta_kw)


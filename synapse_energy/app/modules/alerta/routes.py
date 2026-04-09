"""
Routes para Alertas - RF1.5
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import SessionLocal
from app.modules.alerta.models import AlertaModel
from app.modules.alerta.service import AlertaService
from app.modules.alerta.schemas import AlertaCreate, AlertaResponse
from app.core.security import get_current_user


router = APIRouter(prefix="/api/alertas", tags=["alertas"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/", response_model=AlertaResponse, status_code=status.HTTP_201_CREATED)
def criar_alerta(
    alerta: AlertaCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Cria alerta"""
    try:
        novo_alerta = AlertaService.criar_alerta(
            db=db,
            contrato_id=alerta.contrato_id,
            titulo=alerta.titulo,
            mensagem=alerta.mensagem,
            tipo=alerta.tipo,
            usuario_id=current_user.id
        )
        return novo_alerta
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[AlertaResponse])
def listar_alertas(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Lista alertas"""
    return db.query(AlertaModel).offset(skip).limit(limit).all()


@router.get("/contrato/{contrato_id}", response_model=List[AlertaResponse])
def listar_alertas_contrato(contrato_id: int, db: Session = Depends(get_db)):
    """Lista alertas por contrato"""
    return db.query(AlertaModel).filter(AlertaModel.contrato_id == contrato_id).all()


@router.get("/nao-lidos/{contrato_id}", response_model=List[AlertaResponse])
def listar_alertas_nao_lidos(contrato_id: int, db: Session = Depends(get_db)):
    """Lista alertas não lidos"""
    return AlertaService.listar_alertas_nao_lidos(db=db, contrato_id=contrato_id)


@router.get("/{alerta_id}", response_model=AlertaResponse)
def obter_alerta(alerta_id: int, db: Session = Depends(get_db)):
    """Obtém alerta"""
    alerta = db.query(AlertaModel).filter(AlertaModel.id == alerta_id).first()
    if not alerta:
        raise HTTPException(status_code=404, detail="Alerta não encontrado")
    return alerta


@router.post("/{alerta_id}/marcar-lido", response_model=AlertaResponse)
def marcar_alerta_lido(alerta_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Marca alerta como lido"""
    return AlertaService.marcar_como_lido(db=db, alerta_id=alerta_id, usuario_id=current_user.id)


@router.post("/{contrato_id}/gerar-alertas-vencimento")
def gerar_alertas_vencimento(contrato_id: int, db: Session = Depends(get_db)):
    """Gera alertas de vencimento"""
    from app.modules.contrato.models import ContratoModel
    contrato = db.query(ContratoModel).filter(ContratoModel.id == contrato_id).first()
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato não encontrado")
    alertas = AlertaService.gerar_alertas_vencimento(db=db, contrato=contrato)
    return {"alertas_gerados": alertas, "quantidade": len(alertas)}


@router.post("/desvio/consumo")
def gerar_alerta_desvio(contrato_id: int, consumo_real: float, consumo_contratado: float, db: Session = Depends(get_db)):
    """Gera alerta de desvio"""
    gerado = AlertaService.gerar_alerta_desvio_consumo(
        db=db,
        contrato_id=contrato_id,
        consumo_real=consumo_real,
        consumo_contratado=consumo_contratado
    )
    return {"alerta_gerado": gerado}


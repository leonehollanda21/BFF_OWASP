"""
Routes para Contratos ACL - RF1.1
Endpoints CRUD para gerenciar contratos ACL com todas validações
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import date
from typing import List
import logging

from app.core.database import SessionLocal
from app.modules.contratoACL.models import ContratoACLModel
from app.modules.contratoACL.service import ContratoACLService
from app.modules.contratoACL.schemas import (
    ContratoACLCreate,
    ContratoACLUpdate,
    ContratoACLResponse
)
from app.core.security import get_current_user


logger = logging.getLogger("synapse")

router = APIRouter(prefix="/api/contratos-acl", tags=["contratos-acl"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================================
# CREATE - Criar Contrato ACL
# ============================================================================

@router.post("/", response_model=ContratoACLResponse, status_code=status.HTTP_201_CREATED)
def criar_contrato_acl(
    contrato: ContratoACLCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):

    request_id = getattr(request.state, "request_id", None)
    client_ip = request.client.host if request.client else None
    logger.info(
        "ACL create start request_id=%s user_id=%s unidade_id=%s fornecedor_id=%s ip=%s",
        request_id,
        getattr(current_user, "id", None),
        contrato.unidade_id,
        contrato.fornecedor_id,
        client_ip,
    )

    try:
        novo_contrato, warnings = ContratoACLService.criar_contrato_acl(
            db=db,
            unidade_id=contrato.unidade_id,
            fornecedor_id=contrato.fornecedor_id,
            data_inicio=contrato.data_inicio,
            data_fim=contrato.data_fim,
            volume_mensal_mwh=contrato.volume_mensal_mwh,
            preco_mwh=contrato.preco_mwh,
            flexibilidade_min=contrato.flexibilidade_min,
            flexibilidade_max=contrato.flexibilidade_max,
            fonte_energia=contrato.fonte_energia,
            indexador_reajuste=contrato.indexador_reajuste,
            sazonalizacao_q1=contrato.sazonalizacao_q1,
            sazonalizacao_q2=contrato.sazonalizacao_q2,
            sazonalizacao_q3=contrato.sazonalizacao_q3,
            sazonalizacao_q4=contrato.sazonalizacao_q4,
            usuario_id=current_user.id,
            ip_address=client_ip,
        )

        logger.info(
            "ACL create success request_id=%s contrato_id=%s warnings=%s",
            request_id,
            getattr(novo_contrato, "id", None),
            warnings,
        )
        return novo_contrato

    except ValueError as e:
        logger.warning("ACL create validation_error request_id=%s detail=%s", request_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ============================================================================
# READ - Obter Contratos ACL
# ============================================================================

@router.get("/", response_model=List[ContratoACLResponse])
def listar_contratos_acl(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Lista todos os contratos ACL com paginação
    """
    contratos = db.query(ContratoACLModel).offset(skip).limit(limit).all()
    return contratos


@router.get("/{contrato_id}", response_model=ContratoACLResponse)
def obter_contrato_acl(
    contrato_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Obtém um contrato ACL específico por ID
    """
    contrato = db.query(ContratoACLModel).filter(
        ContratoACLModel.id == contrato_id
    ).first()

    if not contrato:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contrato ACL {contrato_id} não encontrado"
        )

    return contrato


@router.get("/unidade/{unidade_id}", response_model=List[ContratoACLResponse])
def listar_contratos_por_unidade(
    unidade_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Lista todos os contratos ACL de uma unidade consumidora
    """
    contratos = db.query(ContratoACLModel).filter(
        ContratoACLModel.unidade_id == unidade_id
    ).all()

    return contratos


# ============================================================================
# UPDATE - Atualizar Contrato ACL
# ============================================================================

@router.put("/{contrato_id}", response_model=ContratoACLResponse)
def atualizar_contrato_acl(
    contrato_id: int,
    contrato_update: ContratoACLUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Atualiza um contrato ACL existente

    Nota: Apenas contratos em status "Rascunho" podem ser editados
    """
    contrato = db.query(ContratoACLModel).filter(
        ContratoACLModel.id == contrato_id
    ).first()

    if not contrato:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contrato ACL {contrato_id} não encontrado"
        )

    # Apenas contratos em rascunho podem ser editados
    if contrato.status != "Rascunho":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Contrato em status '{contrato.status}' não pode ser editado"
        )

    # Atualizar campos fornecidos
    update_data = contrato_update.dict(exclude_unset=True)

    # Se sazonalização foi alterada, validar
    if any(k in update_data for k in ["sazonalizacao_q1", "sazonalizacao_q2", "sazonalizacao_q3", "sazonalizacao_q4"]):
        q1 = update_data.get("sazonalizacao_q1", contrato.sazonalizacao_q1)
        q2 = update_data.get("sazonalizacao_q2", contrato.sazonalizacao_q2)
        q3 = update_data.get("sazonalizacao_q3", contrato.sazonalizacao_q3)
        q4 = update_data.get("sazonalizacao_q4", contrato.sazonalizacao_q4)

        valido, msg = ContratoACLService.validar_sazonalizacao(q1, q2, q3, q4)
        if not valido:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=msg
            )

    # Se volume foi alterado, validar
    if "volume_mensal_mwh" in update_data:
        valido, msg = ContratoACLService.validar_volume_regulatorio(
            update_data["volume_mensal_mwh"]
        )
        if not valido:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=msg
            )

    # Se flexibilidade foi alterada, validar
    if "flexibilidade_min" in update_data or "flexibilidade_max" in update_data:
        flex_min = update_data.get("flexibilidade_min", contrato.flexibilidade_min)
        flex_max = update_data.get("flexibilidade_max", contrato.flexibilidade_max)

        valido, msg = ContratoACLService.validar_flexibilidade(flex_min, flex_max)
        if not valido:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=msg
            )

    # Aplicar atualizações
    for key, value in update_data.items():
        setattr(contrato, key, value)

    db.commit()
    db.refresh(contrato)

    return contrato


# ============================================================================
# DELETE - Deletar Contrato ACL
# ============================================================================

@router.delete("/{contrato_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_contrato_acl(
    contrato_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Deleta um contrato ACL (apenas se em status Rascunho)
    """
    contrato = db.query(ContratoACLModel).filter(
        ContratoACLModel.id == contrato_id
    ).first()

    if not contrato:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contrato ACL {contrato_id} não encontrado"
        )

    # Apenas contratos em rascunho podem ser deletados
    if contrato.status != "Rascunho":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Contrato em status '{contrato.status}' não pode ser deletado"
        )

    db.delete(contrato)
    db.commit()


# ============================================================================
# ACTIONS - Ações Específicas
# ============================================================================

@router.post("/{contrato_id}/ativar", response_model=ContratoACLResponse)
def ativar_contrato_acl(
    contrato_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Ativa um contrato ACL (muda status de Rascunho para Ativo)
    """
    contrato = db.query(ContratoACLModel).filter(
        ContratoACLModel.id == contrato_id
    ).first()

    if not contrato:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contrato ACL {contrato_id} não encontrado"
        )

    if contrato.status != "Rascunho":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Apenas contratos em Rascunho podem ser ativados"
        )

    contrato.status = "Ativo"
    db.commit()
    db.refresh(contrato)

    return contrato


@router.post("/{contrato_id}/gerar-alertas", response_model=dict)
def gerar_alertas_contrato_acl(
    contrato_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Gera alertas de vencimento para o contrato ACL
    (180/90/60 dias conforme RF1.5)
    """
    contrato = db.query(ContratoACLModel).filter(
        ContratoACLModel.id == contrato_id
    ).first()

    if not contrato:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contrato ACL {contrato_id} não encontrado"
        )

    alertas_gerados = ContratoACLService.gerar_alertas_vencimento(db, contrato)

    return {
        "contrato_id": contrato_id,
        "alertas_gerados": alertas_gerados,
        "quantidade": len(alertas_gerados)
    }


# ============================================================================
# VALIDAÇÃO - Endpoints para testar validações
# ============================================================================

@router.post("/validar/sazonalizacao")
def validar_sazonalizacao_endpoint(
    q1: float,
    q2: float,
    q3: float,
    q4: float
):
    """
    Valida se sazonalização soma 100%
    """
    valido, msg = ContratoACLService.validar_sazonalizacao(q1, q2, q3, q4)

    return {
        "valido": valido,
        "mensagem": msg,
        "soma": q1 + q2 + q3 + q4,
        "percentual": (q1 + q2 + q3 + q4) * 100
    }


@router.post("/validar/volume")
def validar_volume_endpoint(volume_mwh: float):
    """
    Valida se volume está dentro do limite CCEE
    """
    valido, msg = ContratoACLService.validar_volume_regulatorio(volume_mwh)

    return {
        "valido": valido,
        "mensagem": msg,
        "volume": volume_mwh,
        "limite_ccee": ContratoACLService.LIMITE_VOLUME_CCEE
    }


@router.post("/validar/flexibilidade")
def validar_flexibilidade_endpoint(flex_min: float, flex_max: float):
    """
    Valida limites de flexibilidade
    """
    valido, msg = ContratoACLService.validar_flexibilidade(flex_min, flex_max)

    return {
        "valido": valido,
        "mensagem": msg,
        "flex_min": flex_min,
        "flex_max": flex_max
    }


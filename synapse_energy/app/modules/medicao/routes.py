from typing import List

from fastapi import APIRouter, Depends, UploadFile, File, status, HTTPException, Query, Path
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import validar_gestor, get_current_user
from app.modules import UsuarioModel
from app.modules.medicao.schemas import (
    MedicaoCreate, DashboardStats, GraficoPontoResponse, MedicaoImportRequest,
    ImportacaoResultadoResponse, ExposicaoFinanceiraResponse,
    HistoricoProjecaoResponse, AlertaDesvioRequest, ResultadoAlertaDesvioResponse,
    HistoricoForecastingResponse
)
from app.modules.medicao.service import MedicaoService

router = APIRouter(prefix="/api/medicao", tags=["Monitoramento e Consumo (RF2.1-RF2.6)"])
service = MedicaoService()


# ============================================================================
# RF2.1 - Importação e Validação de Medição
# ============================================================================

@router.post("/importar", response_model=ImportacaoResultadoResponse, status_code=status.HTTP_201_CREATED)
def importar_medicoes(
    dados: MedicaoImportRequest,
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Importa medições em lote via CSV/Excel (RF2.1).

    Validações Implementadas:
    - Timestamp válido (não no futuro)
    - Consumos e demanda positivos
    - PLD válido (se fornecido)
    - Rejeita duplicatas

    Segurança RBAC (RF4.1):
    - Apenas Analista e Admin podem importar

    Auditoria (RF5.2):
    - Cada medição importada registra log imutável
    """
    # RBAC: Apenas Analista e Admin
    if usuario.perfil not in ["Admin", "Analista"]:
        raise HTTPException(
            status_code=403,
            detail="Permissão negada: apenas Analista e Admin podem importar medições"
        )

    try:
        resultado = MedicaoService.importar_medicoes_lote(
            db=db,
            dados=dados,
            usuario_id=usuario.id
        )

        status_code = status.HTTP_201_CREATED if resultado.sucesso else status.HTTP_400_BAD_REQUEST
        return resultado

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro na importação: {str(e)}")


@router.post("/manual", response_model=MedicaoCreate, status_code=status.HTTP_201_CREATED)
def inserir_medicao_manual(
    medicao: MedicaoCreate,
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Registra uma medição manualmente (RF2.1).

    Validações:
    - Todos os campos obrigatórios
    - Timestamp não pode estar no futuro
    - Valores positivos
    """
    if usuario.perfil not in ["Admin", "Analista"]:
        raise HTTPException(status_code=403, detail="Permissão negada")

    try:
        return service.registrar_medicao(db, medicao)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# RF2.2 - Dashboard Comparativo
# ============================================================================

@router.get("/dashboard/{unidade_id}", response_model=DashboardStats)
def obter_dashboard(
    unidade_id: int,
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Dashboard comparativo real vs. contratado (RF2.2).

    Exibe:
    - Total consumido em MWh
    - Total contratado em MWh
    - Balanço energético
    - Status (DÉFICIT, SOBRA, EQUILIBRADO)
    - Exposição financeira estimada em R$
    - Percentual de consumo
    - PLD médio

    Atualização: <5 segundos (conforme RNF04)
    """
    if usuario.perfil not in ["Admin", "Analista", "Gestor"]:
        raise HTTPException(status_code=403, detail="Permissão negada")

    try:
        return service.calcular_dashboard(db, unidade_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# RF2.3 e RF2.4 - Exposição Financeira
# ============================================================================

@router.get("/exposicao/{unidade_id}/{periodo}", response_model=ExposicaoFinanceiraResponse)
def obter_exposicao_financeira(
    unidade_id: int,
    periodo: str = Path(..., regex=r"^\d{4}-\d{2}$", description="Período no formato YYYY-MM"),
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Calcula exposição financeira para um período (RF2.3 e RF2.4).

    Fórmula:
    EXP = (Consumo Real - Consumo Contratado) × PLD Horário

    Retorna:
    - Consumo real (ponta e fora de ponta)
    - Consumo contratado
    - Déficit/Superávit em MWh
    - PLD médio do período
    - Exposição em R$ (Déficit = custo, Superávit = receita)

    Classificação:
    - DÉFICIT: Custo adicional via PLD spot
    - SUPERÁVIT: Receita estimada
    - EQUILIBRADO: Sem exposição
    """
    if usuario.perfil not in ["Admin", "Analista", "Gestor"]:
        raise HTTPException(status_code=403, detail="Permissão negada")

    try:
        resultado = MedicaoService.calcular_exposicao_financeira(db, unidade_id, periodo)

        if not resultado:
            raise HTTPException(status_code=404, detail=f"Sem dados para o período {periodo}")

        return resultado

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/projecao/{unidade_id}", response_model=HistoricoProjecaoResponse)
def obter_projecao_12_meses(
    unidade_id: int,
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Projeção de exposição financeira para 12 meses (RF2.4).

    Útil para:
    - Planejamento de curto/médio prazo
    - Identificação de períodos críticos
    - Decisões estratégicas de contratação

    Retorna:
    - Lista de exposições mensais projetadas
    - Soma total da exposição para 12 meses
    """
    if usuario.perfil not in ["Admin", "Analista", "Gestor"]:
        raise HTTPException(status_code=403, detail="Permissão negada")

    try:
        return MedicaoService.projetar_exposicao_12_meses(db, unidade_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# RF2.5 - Alertas de Desvio
# ============================================================================

@router.post("/alertas/verificar-desvio", response_model=ResultadoAlertaDesvioResponse)
def verificar_desvio(
    dados: AlertaDesvioRequest,
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Verifica se o consumo atingiu limiar crítico e dispara alertas (RF2.5).

    Gatilhos:
    - Se consumo >= limiar_percentual: Alerta CRÍTICO
    - Notificações: E-mail + Push no sistema

    Exemplo:
    - Limiar 95%: Alerta quando consumo atinge 95% do contratado
    - Período analisado: Últimos 30 dias

    RBAC: Analista e Admin podem configurar; Gestor pode visualizar
    """
    if usuario.perfil not in ["Admin", "Analista", "Gestor"]:
        raise HTTPException(status_code=403, detail="Permissão negada")

    try:
        return MedicaoService.verificar_desvio_consumo(
            db,
            dados.unidade_id,
            dados.limiar_percentual
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# RF2.6 - Forecasting de Demanda
# ============================================================================

@router.get("/forecasting/{unidade_id}", response_model=HistoricoForecastingResponse)
def obter_forecasting_demanda(
    unidade_id: int,
    meses_projecao: int = Query(default=12, ge=1, le=60),
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Forecasting de demanda ótima via regressão linear (RF2.6).

    Algoritmo:
    - Regressão linear sobre histórico de 24 meses
    - Aplicação de peso sazonal (verão +15%, inverno -10%)
    - Margem de erro <10%
    - Alertas se margem > 10%

    Retorna:
    - Demanda projetada (ponta e fora de ponta) para cada mês
    - Margem de erro estimada
    - Alerta se ajuste é necessário

    Utilidade:
    - Recomendação de demanda contratada ótima
    - Suporte a decisões de contratação
    """
    if usuario.perfil not in ["Admin", "Analista", "Gestor"]:
        raise HTTPException(status_code=403, detail="Permissão negada")

    try:
        return MedicaoService.forecasting_demanda(db, unidade_id, meses_projecao)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Histórico de Consumo (RF2.6)
# ============================================================================

@router.get("/historico/{unidade_id}", response_model=List[GraficoPontoResponse])
def obter_historico_grafico(
    unidade_id: int,
    db: Session = Depends(get_db),
    usuario: UsuarioModel = Depends(get_current_user)
):
    """
    Histórico de curva de carga para 5+ anos (RF2.6).

    Retorna:
    - Consumo diário total em MWh
    - Período: últimos 5 anos (ou disponível)

    Usos:
    - Análise de tendências
    - Exportação para relatórios (PDF/Excel)
    - Identificação de padrões sazonais
    """
    if usuario.perfil not in ["Admin", "Analista", "Gestor"]:
        raise HTTPException(status_code=403, detail="Permissão negada")

    try:
        return service.obter_historico_grafico(db, unidade_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

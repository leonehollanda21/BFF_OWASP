from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date


# ============================================================================
# RF2.1 - Importação de Medições
# ============================================================================

class MedicaoCreate(BaseModel):
    """Schema para criação de medição manual (RF2.1)"""
    timestamp: datetime = Field(..., description="Data/hora da medição (ISO 8601)")
    consumo_ponta_kwh: float = Field(..., gt=0, description="Consumo ponta em kWh")
    consumo_fora_ponta_kwh: float = Field(..., gt=0, description="Consumo fora de ponta em kWh")
    demanda_medida_kw: float = Field(..., gt=0, description="Demanda medida em kW")
    pld_hora: Optional[float] = Field(None, description="Preço de Liquidação em R$/MWh (opcional)")
    unidade_id: int = Field(..., description="ID da unidade consumidora")


class MedicaoImportRequest(BaseModel):
    """Schema para importação em lote (RF2.1)"""
    unidade_id: int = Field(..., description="ID da unidade consumidora")
    medicoes: List[MedicaoCreate] = Field(..., min_items=1, description="Lista de medições")

    class Config:
        json_schema_extra = {
            "example": {
                "unidade_id": 1,
                "medicoes": [
                    {
                        "timestamp": "2024-01-01T14:30:00",
                        "consumo_ponta_kwh": 150.5,
                        "consumo_fora_ponta_kwh": 200.3,
                        "demanda_medida_kw": 45.2,
                        "pld_hora": 250.50
                    }
                ]
            }
        }


class MedicaoResponse(BaseModel):
    """Schema de resposta para medição"""
    id: int
    timestamp: datetime
    consumo_ponta_kwh: float
    consumo_fora_ponta_kwh: float
    demanda_medida_kw: float
    pld_hora: Optional[float]
    unidade_id: int

    class Config:
        from_attributes = True


# ============================================================================
# RF2.3 e RF2.4 - Exposição Financeira
# ============================================================================

class ExposicaoFinanceiraResponse(BaseModel):
    """Cálculo de exposição financeira (RF2.3 e RF2.4)"""
    periodo: str = Field(..., description="Período analisado (ex: 2024-01)")
    consumo_real_mwh_ponta: float = Field(..., description="Consumo real ponta em MWh")
    consumo_real_mwh_fora_ponta: float = Field(..., description="Consumo real fora ponta em MWh")
    consumo_real_total_mwh: float = Field(..., description="Total consumido em MWh")

    consumo_contratado_mwh_ponta: float = Field(..., description="Consumo contratado ponta")
    consumo_contratado_mwh_fora_ponta: float = Field(..., description="Consumo contratado fora ponta")
    consumo_contratado_total_mwh: float = Field(..., description="Total contratado em MWh")

    deficit_ponta_mwh: Optional[float] = Field(None, description="Déficit em ponta (negativo = superávit)")
    deficit_fora_ponta_mwh: Optional[float] = Field(None, description="Déficit fora ponta")
    deficit_total_mwh: Optional[float] = Field(None, description="Déficit total")

    pld_medio_horario: float = Field(..., description="PLD médio horário em R$/MWh")

    # Fórmula: EXP = (Consumo Real - Consumo Contratado) × PLD Horário
    exposicao_ponta_r: float = Field(..., description="Exposição ponta em R$")
    exposicao_fora_ponta_r: float = Field(..., description="Exposição fora ponta em R$")
    exposicao_total_r: float = Field(..., description="Exposição total em R$")

    tipo_exposicao: str = Field(..., description="DÉFICIT (custo), SUPERÁVIT (receita), ou EQUILIBRADO")

    class Config:
        json_schema_extra = {
            "example": {
                "periodo": "2024-01",
                "consumo_real_mwh_ponta": 150.5,
                "consumo_real_mwh_fora_ponta": 200.3,
                "consumo_real_total_mwh": 350.8,
                "consumo_contratado_mwh_ponta": 140.0,
                "consumo_contratado_mwh_fora_ponta": 210.0,
                "consumo_contratado_total_mwh": 350.0,
                "deficit_ponta_mwh": 10.5,
                "deficit_fora_ponta_mwh": -9.7,
                "deficit_total_mwh": 0.8,
                "pld_medio_horario": 250.50,
                "exposicao_ponta_r": 2637.75,
                "exposicao_fora_ponta_r": -2434.85,
                "exposicao_total_r": 202.90,
                "tipo_exposicao": "DÉFICIT"
            }
        }


# ============================================================================
# RF2.5 - Alertas de Desvio
# ============================================================================

class AlertaDesvioRequest(BaseModel):
    """Configuração de alertas de desvio (RF2.5)"""
    unidade_id: int = Field(..., description="ID da unidade consumidora")
    limiar_percentual: float = Field(..., ge=50, le=100, description="Percentual limite (50-100%)")
    tipo_alerta: str = Field(..., description="CONSUMO_PONTA, CONSUMO_FORA_PONTA, ou AMBOS")


class ResultadoAlertaDesvioResponse(BaseModel):
    """Resposta de verificação de desvio"""
    alerta_disparado: bool = Field(..., description="Se o gatilho foi acionado")
    percentual_consumido_ponta: float = Field(..., description="Percentual do contratado em ponta")
    percentual_consumido_fora_ponta: float = Field(..., description="Percentual do contratado fora ponta")
    mensagem: str = Field(..., description="Mensagem descritiva do status")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# RF2.2 e RF2.4 - Dashboard e Estatísticas
# ============================================================================

class DashboardStats(BaseModel):
    """Dashboard comparativo (RF2.2 e RF2.4)"""
    total_consumido_mwh: float = Field(..., description="Total consumido em MWh")
    total_contratado_mwh: float = Field(..., description="Total contratado em MWh")
    balanco_energetico_mwh: float = Field(..., description="Sobra ou Déficit em MWh")
    status: str = Field(..., description="DÉFICIT, SOBRA, EQUILIBRADO")
    exposicao_financeira_estimada: float = Field(..., description="Exposição em R$")
    percentual_consumo: float = Field(..., description="Percentual do contratado consumido")
    pld_medio: float = Field(..., description="PLD médio em R$/MWh")

    class Config:
        json_schema_extra = {
            "example": {
                "total_consumido_mwh": 350.8,
                "total_contratado_mwh": 350.0,
                "balanco_energetico_mwh": -0.8,
                "status": "DÉFICIT",
                "exposicao_financeira_estimada": 202.90,
                "percentual_consumo": 100.23,
                "pld_medio": 250.50
            }
        }


class GraficoPontoResponse(BaseModel):
    """Ponto no gráfico histórico"""
    data: date
    consumo_total_mwh: float

    class Config:
        from_attributes = True


class ProjecaoExposicaoResponse(BaseModel):
    """Projeção de exposição para 12 meses (RF2.4)"""
    mes_ano: str = Field(..., description="Mês-Ano (YYYY-MM)")
    exposicao_projetada_r: float = Field(..., description="Exposição projetada em R$")
    tipo: str = Field(..., description="DÉFICIT ou SUPERÁVIT")

    class Config:
        json_schema_extra = {
            "example": {
                "mes_ano": "2024-02",
                "exposicao_projetada_r": 250.00,
                "tipo": "DÉFICIT"
            }
        }


class HistoricoProjecaoResponse(BaseModel):
    """Histórico completo de projeções"""
    unidade_id: int
    data_calculo: datetime
    projecoes: List[ProjecaoExposicaoResponse]
    exposicao_total_projetada_r: float = Field(..., description="Soma de todas as exposições")


class ImportacaoResultadoResponse(BaseModel):
    """Resultado da importação em lote"""
    sucesso: bool = Field(..., description="Se a importação foi bem-sucedida")
    total_registros: int = Field(..., description="Total de registros processados")
    registros_inseridos: int = Field(..., description="Registros inseridos com sucesso")
    registros_falhados: int = Field(..., description="Registros com erro")
    erros: Optional[List[Dict[str, Any]]] = Field(None, description="Lista de erros detalhados")
    mensagem: str = Field(..., description="Mensagem descritiva do resultado")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ForecastingDemandaRequest(BaseModel):
    """Request para forecasting de demanda (RF2.6)"""
    unidade_id: int = Field(..., description="ID da unidade consumidora")
    meses_projecao: int = Field(default=12, ge=1, le=60, description="Quantidade de meses a projetar")


class ForecastingDemandaResponse(BaseModel):
    """Resposta de forecasting (RF2.6)"""
    mes_ano: str = Field(..., description="Mês-Ano projetado")
    demanda_projetada_kw_ponta: float = Field(..., description="Demanda projetada ponta em kW")
    demanda_projetada_kw_fora_ponta: float = Field(..., description="Demanda projetada fora ponta em kW")
    demanda_projetada_total_kw: float = Field(..., description="Demanda total projetada")
    margem_erro_percentual: float = Field(..., description="Margem de erro estimada (%)")
    alerta_ajuste_necessario: bool = Field(False, description="Se margem de erro > 10%")

    class Config:
        json_schema_extra = {
            "example": {
                "mes_ano": "2024-02",
                "demanda_projetada_kw_ponta": 48.2,
                "demanda_projetada_kw_fora_ponta": 52.1,
                "demanda_projetada_total_kw": 100.3,
                "margem_erro_percentual": 8.5,
                "alerta_ajuste_necessario": False
            }
        }


class HistoricoForecastingResponse(BaseModel):
    """Histórico de forecasting"""
    unidade_id: int
    data_calculo: datetime
    previsoes: List[ForecastingDemandaResponse]

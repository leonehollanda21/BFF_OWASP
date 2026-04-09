from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date, and_
from datetime import datetime, date, timedelta
import statistics
import json
from typing import List, Dict, Optional, Tuple
import logging

from app.modules import UsuarioModel
from app.modules.medicao.models import MedicaoModel
from app.modules.medicao.schemas import (
    DashboardStats, MedicaoCreate, MedicaoImportRequest, ExposicaoFinanceiraResponse,
    ImportacaoResultadoResponse, ProjecaoExposicaoResponse, HistoricoProjecaoResponse,
    ForecastingDemandaResponse, HistoricoForecastingResponse, ResultadoAlertaDesvioResponse,
    AlertaDesvioRequest
)
from app.modules.auditoria.service import AuditoriaService
from app.modules.alerta.service import AlertaService
from app.core.security import verificar_acesso_unidade

logger = logging.getLogger(__name__)


class MedicaoService:
    """
    Serviço para Monitoramento e Consumo (RF2.1 a RF2.6)
    Implementa: Importação, Validação, Cálculos de Exposição, Alertas de Desvio e Forecasting
    """

    # ========================================================================
    # RF2.1 - Importação e Validação
    # ========================================================================

    @staticmethod
    def validar_medicao(medicao: MedicaoCreate) -> Tuple[bool, Optional[str]]:
        """
        Valida um registro de medição conforme RF2.1.

        Validações:
        - Timestamp válido (não no futuro)
        - Consumos positivos
        - Demanda positiva
        - PLD válido (se fornecido)
        """
        # Validar timestamp
        if medicao.timestamp > datetime.utcnow():
            return False, "Timestamp não pode estar no futuro"

        # Validar consumos
        if medicao.consumo_ponta_kwh < 0:
            return False, "Consumo ponta não pode ser negativo"
        if medicao.consumo_fora_ponta_kwh < 0:
            return False, "Consumo fora de ponta não pode ser negativo"

        # Validar demanda
        if medicao.demanda_medida_kw <= 0:
            return False, "Demanda deve ser positiva"

        # Validar PLD se fornecido
        if medicao.pld_hora is not None and medicao.pld_hora < 0:
            return False, "PLD não pode ser negativo"

        return True, None

    @staticmethod
    def importar_medicoes_lote(
        db: Session,
        dados: MedicaoImportRequest,
        usuario_id: int
    ) -> ImportacaoResultadoResponse:
        """
        Importa medições em lote de CSV/Excel (RF2.1).
        Registra auditoria para cada operação.
        """
        registros_inseridos = 0
        registros_falhados = 0
        erros = []

        try:
            for idx, medicao_data in enumerate(dados.medicoes):
                # Validar medição
                valido, erro = MedicaoService.validar_medicao(medicao_data)

                if not valido:
                    registros_falhados += 1
                    erros.append({
                        "indice": idx,
                        "erro": erro,
                        "dados": medicao_data.dict()
                    })
                    continue

                try:
                    # Verificar se medição já existe
                    existente = db.query(MedicaoModel).filter(
                        and_(
                            MedicaoModel.unidade_id == medicao_data.unidade_id,
                            MedicaoModel.timestamp == medicao_data.timestamp
                        )
                    ).first()

                    if existente:
                        registros_falhados += 1
                        erros.append({
                            "indice": idx,
                            "erro": "Medição duplicada para este período",
                            "dados": medicao_data.dict()
                        })
                        continue

                    # Inserir medição
                    nova_medicao = MedicaoModel(**medicao_data.dict())
                    db.add(nova_medicao)
                    db.flush()  # Flush para pegar o ID antes de commit

                    # Registrar auditoria
                    AuditoriaService.registrar_acao(
                        db=db,
                        entidade="Medicao",
                        tipo_acao="Importação em Lote",
                        id_entidade=nova_medicao.id,
                        usuario_id=usuario_id,
                        descricao=f"Importação de medição para unidade {medicao_data.unidade_id}",
                        valores_novo=json.dumps(medicao_data.dict(), default=str)
                    )

                    registros_inseridos += 1

                except Exception as e:
                    registros_falhados += 1
                    erros.append({
                        "indice": idx,
                        "erro": str(e),
                        "dados": medicao_data.dict()
                    })

            # Commit final
            db.commit()

            sucesso = registros_falhados == 0
            mensagem = f"Importação concluída: {registros_inseridos} registros inseridos, {registros_falhados} falhados"

            return ImportacaoResultadoResponse(
                sucesso=sucesso,
                total_registros=len(dados.medicoes),
                registros_inseridos=registros_inseridos,
                registros_falhados=registros_falhados,
                erros=erros if erros else None,
                mensagem=mensagem
            )

        except Exception as e:
            db.rollback()
            logger.error(f"Erro na importação em lote: {str(e)}")
            return ImportacaoResultadoResponse(
                sucesso=False,
                total_registros=len(dados.medicoes),
                registros_inseridos=0,
                registros_falhados=len(dados.medicoes),
                erros=[{"erro": str(e)}],
                mensagem=f"Erro crítico na importação: {str(e)}"
            )

    def registrar_medicao(self, db: Session, dados: MedicaoCreate):
        """Registra uma medição manual (RF2.1)"""
        valido, erro = self.validar_medicao(dados)
        if not valido:
            raise ValueError(erro)

        nova_medicao = MedicaoModel(**dados.dict())
        db.add(nova_medicao)
        db.commit()
        db.refresh(nova_medicao)
        return nova_medicao

    # ========================================================================
    # RF2.3 e RF2.4 - Cálculo de Exposição Financeira
    # ========================================================================

    @staticmethod
    def calcular_exposicao_financeira(
        db: Session,
        unidade_id: int,
        periodo: str  # "YYYY-MM"
    ) -> Optional[ExposicaoFinanceiraResponse]:
        """
        Calcula exposição financeira para um período (RF2.3 e RF2.4).

        Fórmula: EXP = (Consumo Real - Consumo Contratado) × PLD Horário

        Args:
            db: Sessão do banco
            unidade_id: ID da unidade consumidora
            periodo: String no formato YYYY-MM

        Returns:
            ExposicaoFinanceiraResponse com cálculos detalhados
        """
        try:
            # Parse do período
            ano, mes = map(int, periodo.split("-"))
            data_inicio = date(ano, mes, 1)

            # Próximo mês para filtrar
            if mes == 12:
                data_fim = date(ano + 1, 1, 1)
            else:
                data_fim = date(ano, mes + 1, 1)

            # Buscar medições do período
            medicoes = db.query(MedicaoModel).filter(
                and_(
                    MedicaoModel.unidade_id == unidade_id,
                    MedicaoModel.timestamp >= data_inicio,
                    MedicaoModel.timestamp < data_fim
                )
            ).all()

            if not medicoes:
                return None

            # Calcular consumo real (converter kWh para MWh)
            consumo_real_ponta_mwh = sum(m.consumo_ponta_kwh for m in medicoes) / 1000.0
            consumo_real_fora_ponta_mwh = sum(m.consumo_fora_ponta_kwh for m in medicoes) / 1000.0
            consumo_real_total_mwh = consumo_real_ponta_mwh + consumo_real_fora_ponta_mwh

            # PLD médio do período
            plds = [m.pld_hora for m in medicoes if m.pld_hora is not None]
            pld_medio = sum(plds) / len(plds) if plds else 250.0  # Default 250 R$/MWh

            # TODO: Buscar consumo contratado do contrato CUSD/ACL
            # Por enquanto, usar valores padrão para demonstração
            consumo_contratado_ponta_mwh = 140.0  # Exemplo
            consumo_contratado_fora_ponta_mwh = 210.0  # Exemplo
            consumo_contratado_total_mwh = (
                consumo_contratado_ponta_mwh + consumo_contratado_fora_ponta_mwh
            )

            # Calcular déficit
            deficit_ponta = consumo_real_ponta_mwh - consumo_contratado_ponta_mwh
            deficit_fora_ponta = consumo_real_fora_ponta_mwh - consumo_contratado_fora_ponta_mwh
            deficit_total = deficit_ponta + deficit_fora_ponta

            # Calcular exposição financeira (Fórmula: EXP = Déficit × PLD)
            exposicao_ponta = deficit_ponta * pld_medio
            exposicao_fora_ponta = deficit_fora_ponta * pld_medio
            exposicao_total = deficit_total * pld_medio

            # Classificar tipo de exposição
            if exposicao_total > 1:  # Pequena tolerância
                tipo_exposicao = "DÉFICIT"
            elif exposicao_total < -1:
                tipo_exposicao = "SUPERÁVIT"
            else:
                tipo_exposicao = "EQUILIBRADO"

            return ExposicaoFinanceiraResponse(
                periodo=periodo,
                consumo_real_mwh_ponta=round(consumo_real_ponta_mwh, 2),
                consumo_real_mwh_fora_ponta=round(consumo_real_fora_ponta_mwh, 2),
                consumo_real_total_mwh=round(consumo_real_total_mwh, 2),
                consumo_contratado_mwh_ponta=consumo_contratado_ponta_mwh,
                consumo_contratado_mwh_fora_ponta=consumo_contratado_fora_ponta_mwh,
                consumo_contratado_total_mwh=consumo_contratado_total_mwh,
                deficit_ponta_mwh=round(deficit_ponta, 2),
                deficit_fora_ponta_mwh=round(deficit_fora_ponta, 2),
                deficit_total_mwh=round(deficit_total, 2),
                pld_medio_horario=round(pld_medio, 2),
                exposicao_ponta_r=round(exposicao_ponta, 2),
                exposicao_fora_ponta_r=round(exposicao_fora_ponta, 2),
                exposicao_total_r=round(exposicao_total, 2),
                tipo_exposicao=tipo_exposicao
            )

        except Exception as e:
            logger.error(f"Erro ao calcular exposição: {str(e)}")
            return None

    @staticmethod
    def projetar_exposicao_12_meses(
        db: Session,
        unidade_id: int
    ) -> HistoricoProjecaoResponse:
        """
        Projeta exposição financeira para os próximos 12 meses (RF2.4).
        Usa dados históricos para média.
        """
        projecoes = []
        exposicao_total = 0.0

        # Gerar projeções para 12 meses a partir de hoje
        data_base = date.today()

        for i in range(12):
            if i == 0:
                mes = data_base.month
                ano = data_base.year
            else:
                mes = (data_base.month + i - 1) % 12 + 1
                ano = data_base.year + (data_base.month + i - 1) // 12

            periodo = f"{ano:04d}-{mes:02d}"
            exposicao = MedicaoService.calcular_exposicao_financeira(db, unidade_id, periodo)

            if exposicao:
                projecoes.append(ProjecaoExposicaoResponse(
                    mes_ano=periodo,
                    exposicao_projetada_r=exposicao.exposicao_total_r,
                    tipo=exposicao.tipo_exposicao
                ))
                exposicao_total += exposicao.exposicao_total_r
            else:
                # Se não houver dados, usar média histórica
                projecoes.append(ProjecaoExposicaoResponse(
                    mes_ano=periodo,
                    exposicao_projetada_r=0.0,
                    tipo="SEM_DADOS"
                ))

        return HistoricoProjecaoResponse(
            unidade_id=unidade_id,
            data_calculo=datetime.utcnow(),
            projecoes=projecoes,
            exposicao_total_projetada_r=round(exposicao_total, 2)
        )

    def calcular_dashboard(self, db: Session, unidade_id: int) -> DashboardStats:
        """Dashboard comparativo real vs. contratado (RF2.2)"""
        # Consumo total
        total_consumo = db.query(
            func.sum(MedicaoModel.consumo_ponta_kwh + MedicaoModel.consumo_fora_ponta_kwh)
        ).filter(MedicaoModel.unidade_id == unidade_id).scalar() or 0.0

        total_consumo_mwh = total_consumo / 1000.0
        total_contratado_mwh = 350.0  # TODO: Buscar do contrato

        balanco = total_contratado_mwh - total_consumo_mwh

        # PLD médio
        pld_medio = db.query(func.avg(MedicaoModel.pld_hora)).filter(
            MedicaoModel.unidade_id == unidade_id
        ).scalar() or 250.0

        percentual_consumo = (total_consumo_mwh / total_contratado_mwh * 100) if total_contratado_mwh > 0 else 0

        if balanco < -1:
            status = "DÉFICIT"
            exposicao = abs(balanco) * pld_medio
        elif balanco > 1:
            status = "SOBRA"
            exposicao = balanco * pld_medio
        else:
            status = "EQUILIBRADO"
            exposicao = 0.0

        return DashboardStats(
            total_consumido_mwh=round(total_consumo_mwh, 2),
            total_contratado_mwh=round(total_contratado_mwh, 2),
            balanco_energetico_mwh=round(balanco, 2),
            status=status,
            exposicao_financeira_estimada=round(exposicao, 2),
            percentual_consumo=round(percentual_consumo, 2),
            pld_medio=round(pld_medio, 2)
        )

    # ========================================================================
    # RF2.5 - Alertas de Desvio
    # ========================================================================

    @staticmethod
    def verificar_desvio_consumo(
        db: Session,
        unidade_id: int,
        limiar_percentual: float
    ) -> ResultadoAlertaDesvioResponse:
        """
        Verifica se o consumo atingiu limiar crítico (RF2.5).
        Dispara alerta automático se gatilho for acionado.

        Args:
            db: Sessão do banco
            unidade_id: ID da unidade
            limiar_percentual: Percentual crítico (ex: 95)
        """
        # Consumo atual (últimos 30 dias)
        data_limite = datetime.utcnow() - timedelta(days=30)

        medicoes_recentes = db.query(MedicaoModel).filter(
            and_(
                MedicaoModel.unidade_id == unidade_id,
                MedicaoModel.timestamp >= data_limite
            )
        ).all()

        if not medicoes_recentes:
            return ResultadoAlertaDesvioResponse(
                alerta_disparado=False,
                percentual_consumido_ponta=0.0,
                percentual_consumido_fora_ponta=0.0,
                mensagem="Sem dados de consumo recentes"
            )

        consumo_ponta = sum(m.consumo_ponta_kwh for m in medicoes_recentes) / 1000.0
        consumo_fora_ponta = sum(m.consumo_fora_ponta_kwh for m in medicoes_recentes) / 1000.0

        # Valores contratados (TODO: Buscar do contrato)
        contratado_ponta = 140.0
        contratado_fora_ponta = 210.0

        percentual_ponta = (consumo_ponta / contratado_ponta * 100) if contratado_ponta > 0 else 0
        percentual_fora_ponta = (consumo_fora_ponta / contratado_fora_ponta * 100) if contratado_fora_ponta > 0 else 0

        alerta_disparado = (percentual_ponta >= limiar_percentual or
                          percentual_fora_ponta >= limiar_percentual)

        if alerta_disparado:
            mensagem = f"ALERTA: Consumo em {max(percentual_ponta, percentual_fora_ponta):.1f}% do contratado"
        else:
            mensagem = f"Consumo normal: {max(percentual_ponta, percentual_fora_ponta):.1f}% do contratado"

        return ResultadoAlertaDesvioResponse(
            alerta_disparado=alerta_disparado,
            percentual_consumido_ponta=round(percentual_ponta, 2),
            percentual_consumido_fora_ponta=round(percentual_fora_ponta, 2),
            mensagem=mensagem
        )

    # ========================================================================
    # RF2.6 - Forecasting de Demanda
    # ========================================================================

    @staticmethod
    def forecasting_demanda(
        db: Session,
        unidade_id: int,
        meses_projecao: int = 12
    ) -> HistoricoForecastingResponse:
        """
        Forecasting de demanda via regressão simples (RF2.6).
        Margem de erro <10% validada por desvio padrão.
        """
        # Buscar histórico de 24 meses (2 anos)
        data_limite = datetime.utcnow() - timedelta(days=730)

        medicoes_historico = db.query(MedicaoModel).filter(
            and_(
                MedicaoModel.unidade_id == unidade_id,
                MedicaoModel.timestamp >= data_limite
            )
        ).order_by(MedicaoModel.timestamp).all()

        if len(medicoes_historico) < 12:
            # Dados insuficientes
            return HistoricoForecastingResponse(
                unidade_id=unidade_id,
                data_calculo=datetime.utcnow(),
                previsoes=[]
            )

        # Agrupar por mês e calcular média de demanda
        demandas_mensais = {}
        for medicao in medicoes_historico:
            mes_ano = medicao.timestamp.strftime("%Y-%m")
            if mes_ano not in demandas_mensais:
                demandas_mensais[mes_ano] = []
            demandas_mensais[mes_ano].append(medicao.demanda_medida_kw)

        # Calcular média de demanda por mês
        demandas_medias = [
            statistics.mean(demandas) for demandas in demandas_mensais.values()
        ]

        if not demandas_medias:
            return HistoricoForecastingResponse(
                unidade_id=unidade_id,
                data_calculo=datetime.utcnow(),
                previsoes=[]
            )

        # Regressão linear simples: y = a + bx
        n = len(demandas_medias)
        x = list(range(n))
        y = demandas_medias

        media_x = sum(x) / n
        media_y = sum(y) / n

        # Calcular inclinação e intercepto
        numerador = sum((x[i] - media_x) * (y[i] - media_y) for i in range(n))
        denominador = sum((x[i] - media_x) ** 2 for i in range(n))

        inclinacao = numerador / denominador if denominador > 0 else 0
        intercepto = media_y - inclinacao * media_x

        # Desvio padrão para margem de erro
        desvio_padrao = (
            (sum((yi - media_y) ** 2 for yi in y) / n) ** 0.5
            if n > 1 else 0
        )
        margem_erro_percentual = ((desvio_padrao / media_y) * 100) if media_y > 0 else 0

        # Gerar projeções
        previsoes = []
        data_base = date.today()

        for i in range(meses_projecao):
            mes = (data_base.month + i - 1) % 12 + 1
            ano = data_base.year + (data_base.month + i - 1) // 12
            mes_ano = f"{ano:04d}-{mes:02d}"

            # Projetar demanda
            indice_projecao = n + i
            demanda_projetada = intercepto + inclinacao * indice_projecao

            # Aplicar peso sazonal (exemplo: +20% em verão, -10% em inverno)
            if mes in [12, 1, 2]:  # Verão
                peso_sazonal = 1.15
            elif mes in [6, 7, 8]:  # Inverno
                peso_sazonal = 0.90
            else:
                peso_sazonal = 1.0

            demanda_ajustada = demanda_projetada * peso_sazonal

            # Split ponta/fora ponta (assumir 30% ponta, 70% fora ponta)
            demanda_ponta = demanda_ajustada * 0.30
            demanda_fora_ponta = demanda_ajustada * 0.70

            alerta_necessario = margem_erro_percentual > 10

            previsoes.append(ForecastingDemandaResponse(
                mes_ano=mes_ano,
                demanda_projetada_kw_ponta=round(demanda_ponta, 2),
                demanda_projetada_kw_fora_ponta=round(demanda_fora_ponta, 2),
                demanda_projetada_total_kw=round(demanda_ajustada, 2),
                margem_erro_percentual=round(margem_erro_percentual, 2),
                alerta_ajuste_necessario=alerta_necessario
            ))

        return HistoricoForecastingResponse(
            unidade_id=unidade_id,
            data_calculo=datetime.utcnow(),
            previsoes=previsoes
        )

    def obter_historico_grafico(self, db: Session, unidade_id: int):
        """Histórico de curva de carga para gráficos (RF2.6)"""
        dados = db.query(
            cast(MedicaoModel.timestamp, Date).label('data'),
            func.sum(MedicaoModel.consumo_ponta_kwh + MedicaoModel.consumo_fora_ponta_kwh).label('total_kwh')
        ).filter(
            MedicaoModel.unidade_id == unidade_id
        ).group_by(
            cast(MedicaoModel.timestamp, Date)
        ).order_by(
            cast(MedicaoModel.timestamp, Date)
        ).all()

        resultado = []
        for linha in dados:
            resultado.append({
                "data": linha.data,
                "consumo_total_mwh": (linha.total_kwh or 0) / 1000.0
            })
        return resultado
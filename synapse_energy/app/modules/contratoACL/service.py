"""
Service para Contratos ACL com todas validações RF1.1
Inclui:
  - Validação de volume regulatório CCEE
  - Validação de sazonalização (deve somar 100%)
  - Cálculo de economia projetada
  - Alertas automáticos de vencimento
"""

from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.modules.contratoACL.models import ContratoACLModel
from app.modules.alerta.models import AlertaModel
from app.modules.auditoria.service import AuditoriaService
import json
import logging

logger = logging.getLogger("synapse")


class ContratoACLService:
    """Service para gerenciar contratos ACL com conformidade RF1.1"""

    # Limite regulatório CCEE para volume mensal (em MWh)
    LIMITE_VOLUME_CCEE = 500.0

    # Tolerância para validação de sazonalização (100% ± X%)
    TOLERANCIA_SAZONALIZACAO = 0.01  # 1%

    @staticmethod
    def validar_sazonalizacao(q1: float, q2: float, q3: float, q4: float) -> tuple[bool, str]:
        """
        Valida se sazonalização soma 100%
        RF1.1: Sazonalização deve somar 100% para período integral

        Retorna: (é_válido, mensagem_erro)
        """
        total = q1 + q2 + q3 + q4

        if abs(total - 1.0) > ContratoACLService.TOLERANCIA_SAZONALIZACAO:
            return (
                False,
                f"Sazonalização deve somar 100%. Soma obtida: {total*100:.2f}%"
            )

        if any(x < 0 or x > 1 for x in [q1, q2, q3, q4]):
            return (
                False,
                "Cada percentual de sazonalização deve estar entre 0% e 100%"
            )

        return (True, "")

    @staticmethod
    def validar_volume_regulatorio(volume_mwh: float) -> tuple[bool, str]:
        """
        Valida se volume não excede limite regulatório CCEE
        RF1.1: Volume não pode exceder ~500 MWh/mês (limite regulatório)

        Retorna: (é_válido, mensagem_erro)
        """
        if volume_mwh <= 0:
            return (False, "Volume deve ser maior que zero")

        if volume_mwh > ContratoACLService.LIMITE_VOLUME_CCEE:
            return (
                False,
                f"Volume ({volume_mwh:.2f} MWh) excede limite regulatório CCEE ({ContratoACLService.LIMITE_VOLUME_CCEE} MWh)"
            )

        return (True, "")

    @staticmethod
    def validar_flexibilidade(flex_min: float, flex_max: float) -> tuple[bool, str]:
        """
        Valida limites de flexibilidade
        RF1.1: Flexibilidade mínima não pode ser maior que máxima

        Retorna: (é_válido, mensagem_erro)
        """
        if flex_min < 0 or flex_max < 0:
            return (False, "Flexibilidade não pode ser negativa")

        if flex_min > 1 or flex_max > 1:
            return (False, "Flexibilidade não pode exceder 100%")

        if flex_min > flex_max:
            return (
                False,
                f"Flexibilidade mínima ({flex_min*100:.2f}%) não pode ser maior que máxima ({flex_max*100:.2f}%)"
            )

        return (True, "")

    @staticmethod
    def criar_contrato_acl(
        db: Session,
        unidade_id: int,
        fornecedor_id: int,
        data_inicio,
        data_fim,
        volume_mensal_mwh: float,
        preco_mwh: float,
        flexibilidade_min: float,
        flexibilidade_max: float,
        fonte_energia: str,
        indexador_reajuste: str,
        sazonalizacao_q1: float,
        sazonalizacao_q2: float,
        sazonalizacao_q3: float,
        sazonalizacao_q4: float,
        usuario_id: int,
        ip_address: str = None
    ) -> tuple[ContratoACLModel, list]:
        """
        Cria contrato ACL com todas as validações RF1.1

        Retorna: (contrato_criado, lista_de_warnings)
        """
        erros = []
        warnings = []

        logger.info(
            "ACL service start unidade_id=%s fornecedor_id=%s usuario_id=%s",
            unidade_id,
            fornecedor_id,
            usuario_id,
        )
        print(f"[ACL] service start unidade_id={unidade_id} fornecedor_id={fornecedor_id} usuario_id={usuario_id}")

        # Validação 1: Sazonalização (RF1.1)
        valido, msg = ContratoACLService.validar_sazonalizacao(
            sazonalizacao_q1, sazonalizacao_q2, sazonalizacao_q3, sazonalizacao_q4
        )
        logger.info("ACL service sazonalizacao valido=%s msg=%s", valido, msg)
        print(f"[ACL] sazonalizacao valido={valido} msg={msg}")
        if not valido:
            erros.append(f"ERRO: {msg}")

        # Validação 2: Volume regulatório (RF1.1)
        valido, msg = ContratoACLService.validar_volume_regulatorio(volume_mensal_mwh)
        if not valido:
            erros.append(f"ERRO: {msg}")

        # Validação 3: Flexibilidade (RF1.1)
        valido, msg = ContratoACLService.validar_flexibilidade(flexibilidade_min, flexibilidade_max)
        if not valido:
            erros.append(f"ERRO: {msg}")

        # Validação 4: Data de início < data de fim
        if data_inicio >= data_fim:
            erros.append("ERRO: Data de início deve ser anterior à data de fim")

        # Se houver erros críticos, retorna
        if erros:
            logger.warning("ACL service validation_errors=%s", erros)
            print(f"[ACL] validation_errors={erros}")
            raise ValueError(" | ".join(erros))

        # Avisos (não bloqueiam criação)
        if flexibilidade_max > 0.95:
            warnings.append("AVISO: Flexibilidade máxima > 95% pode gerar exposição ao PLD")

        if preco_mwh > 500:  # Valor alerta arbitrário
            warnings.append("AVISO: Preço acima de R$ 500/MWh - validar com mercado")

        # Criar contrato
        try:
            novo_contrato = ContratoACLModel(
                unidade_id=unidade_id,
                fornecedor_id=fornecedor_id,
                data_inicio=data_inicio,
                data_fim=data_fim,
                volume_mensal_mwh=volume_mensal_mwh,
                preco_mwh=preco_mwh,
                flexibilidade_min=flexibilidade_min,
                flexibilidade_max=flexibilidade_max,
                fonte_energia=fonte_energia,
                indexador_reajuste=indexador_reajuste,
                sazonalizacao_q1=sazonalizacao_q1,
                sazonalizacao_q2=sazonalizacao_q2,
                sazonalizacao_q3=sazonalizacao_q3,
                sazonalizacao_q4=sazonalizacao_q4,
                status="Rascunho"
            )
            db.add(novo_contrato)
            db.flush()  # Obter ID
            logger.info("ACL service flush ok contrato_id=%s", novo_contrato.id)
            print(f"[ACL] flush ok contrato_id={novo_contrato.id}")
        except Exception as e:
            logger.exception("ACL service error during flush err=%s", repr(e))
            print(f"[ACL] error during flush err={repr(e)}")
            raise

        # Registrar auditoria (RF1.1 + RF5.2)
        try:
            AuditoriaService.registrar_acao(
                db=db,
                entidade="ContratoACL",
                tipo_acao="Criação",
                id_entidade=novo_contrato.id,
                usuario_id=usuario_id,
                descricao=f"Contrato ACL criado: {volume_mensal_mwh:.2f} MWh @ R${preco_mwh:.2f}/MWh",
                valores_novo=json.dumps({
                    "tipo": "ACL",
                    "volume_mensal": volume_mensal_mwh,
                    "preco": preco_mwh,
                    "fonte": fonte_energia,
                    "indexador": indexador_reajuste,
                    "sazonalizacao": {
                        "Q1": sazonalizacao_q1 * 100,
                        "Q2": sazonalizacao_q2 * 100,
                        "Q3": sazonalizacao_q3 * 100,
                        "Q4": sazonalizacao_q4 * 100
                    }
                }),
                endereco_ip=ip_address
            )
            logger.info("ACL service auditoria ok contrato_id=%s", novo_contrato.id)
            print(f"[ACL] auditoria ok contrato_id={novo_contrato.id}")
        except Exception as e:
            logger.exception("ACL service auditoria error contrato_id=%s err=%s", novo_contrato.id, repr(e))
            print(f"[ACL] auditoria error contrato_id={novo_contrato.id} err={repr(e)}")
            raise

        try:
            db.commit()
            db.refresh(novo_contrato)
            logger.info("ACL service commit ok contrato_id=%s", novo_contrato.id)
            print(f"[ACL] commit ok contrato_id={novo_contrato.id}")
        except Exception as e:
            logger.exception("ACL service commit error contrato_id=%s err=%s", novo_contrato.id, repr(e))
            print(f"[ACL] commit error contrato_id={novo_contrato.id} err={repr(e)}")
            raise

        return novo_contrato, warnings

    @staticmethod
    def gerar_alertas_vencimento(db: Session, contrato: ContratoACLModel):
        """
        Gera alertas de vencimento 180/90/60 dias antes
        RF1.5: Alertas automáticos com antecedência (180/90/60 dias)
        """
        hoje = datetime.now().date()
        dias_para_vencimento = (contrato.data_fim - hoje).days

        alertas_gerados = []

        # Alerta 180 dias antes
        if dias_para_vencimento == 180:
            alerta = AlertaModel(
                titulo=f"Contrato ACL vencerá em 180 dias",
                mensagem=f"Contrato {contrato.id} com {contrato.fornecedor.razao_social} vence em {contrato.data_fim}. Iniciar processo de renovação.",
                tipo="Vencimento",
                contrato_id=contrato.id,
                lido=False
            )
            db.add(alerta)
            alertas_gerados.append("180 dias")

        # Alerta 90 dias antes
        if dias_para_vencimento == 90:
            alerta = AlertaModel(
                titulo=f"Contrato ACL vencerá em 90 dias",
                mensagem=f"Contrato {contrato.id} vence em {contrato.data_fim}. Acelerar cotações com fornecedores alternativos.",
                tipo="Vencimento",
                contrato_id=contrato.id,
                lido=False
            )
            db.add(alerta)
            alertas_gerados.append("90 dias")

        # Alerta 60 dias antes
        if dias_para_vencimento == 60:
            alerta = AlertaModel(
                titulo=f"URGENTE: Contrato ACL vencerá em 60 dias",
                mensagem=f"URGENTE: Contrato {contrato.id} vence em {contrato.data_fim}. Decisão de renovação deve ser tomada agora.",
                tipo="Vencimento",
                contrato_id=contrato.id,
                lido=False
            )
            db.add(alerta)
            alertas_gerados.append("60 dias")

        if alertas_gerados:
            db.commit()

        return alertas_gerados


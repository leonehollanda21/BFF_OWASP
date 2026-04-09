"""
Service para Contratos CUSD com todas validações RF1.2
Inclui:
  - Validação de demanda (ponta/fora ponta)
  - Cálculo automático de encargos ANEEL (CDE/ESS)
  - Validação de subgrupo tarifário
  - Alertas automáticos de desvio (95% do contratado)
"""

from sqlalchemy.orm import Session
from datetime import datetime
from app.modules.contradorCUSD.models import ContratoCUSDModel
from app.modules.alerta.models import AlertaModel
from app.modules.auditoria.service import AuditoriaService
import json


class ContratoCUSDService:
    """Service para gerenciar contratos CUSD com conformidade RF1.2"""

    # Subgrupos tarifários permitidos conforme ANEEL
    SUBGRUPOS_VALIDOS = [
        "A4", "A3", "A2", "A1", "A0",  # Alta tensão
        "B1", "B2", "B3", "B4"  # Baixa tensão
    ]

    # Valores estimados de encargos (em R$/kWh) - devem vir da API ANEEL em produção
    ENCARGOS_ESTIMADOS = {
        "CDE_ponta": 0.050,  # R$/kWh
        "CDE_fora_ponta": 0.040,  # R$/kWh
        "ESS": 0.025  # R$/kWh (fixo)
    }

    @staticmethod
    def validar_subgrupo(subgrupo: str) -> tuple[bool, str]:
        """
        Valida se subgrupo tarifário é válido conforme ANEEL
        RF1.2: Subgrupo deve estar em lista regulatória

        Retorna: (é_válido, mensagem_erro)
        """
        if not subgrupo:
            return (False, "Subgrupo tarifário é obrigatório")

        if subgrupo.upper() not in ContratoCUSDService.SUBGRUPOS_VALIDOS:
            return (
                False,
                f"Subgrupo '{subgrupo}' inválido. Válidos: {', '.join(ContratoCUSDService.SUBGRUPOS_VALIDOS)}"
            )

        return (True, "")

    @staticmethod
    def validar_demanda(demanda_ponta_kw: float, demanda_fora_ponta_kw: float) -> tuple[bool, str]:
        """
        Valida demandas contratadas
        RF1.2: Demanda deve ser > 0 e validar contra consumo histórico (min 95%)

        Retorna: (é_válido, mensagem_erro)
        """
        if demanda_ponta_kw <= 0:
            return (False, "Demanda ponta deve ser maior que zero")

        if demanda_fora_ponta_kw <= 0:
            return (False, "Demanda fora de ponta deve ser maior que zero")

        # Nota: Validação contra histórico feito no service ao atualizar

        return (True, "")

    @staticmethod
    def validar_tarifas(tarifa_ponta: float, tarifa_fora_ponta: float) -> tuple[bool, str]:
        """
        Valida tarifas fio
        RF1.2: Tarifas fio devem ser > 0 (dados ANEEL)

        Retorna: (é_válido, mensagem_erro)
        """
        if tarifa_ponta <= 0:
            return (False, "Tarifa fio ponta deve ser maior que zero")

        if tarifa_fora_ponta <= 0:
            return (False, "Tarifa fio fora de ponta deve ser maior que zero")

        # Aviso se tarifa acima de limite razoável
        if tarifa_ponta > 2.0 or tarifa_fora_ponta > 2.0:
            return (True, "AVISO: Tarifas fio acima do esperado - validar com ANEEL")

        return (True, "")

    @staticmethod
    def calcular_encargos_aneel(subgrupo: str, demanda_ponta: float, demanda_fora_ponta: float) -> dict:
        """
        Calcula encargos CDE e ESS automaticamente
        RF1.2: Encargos devem ser calculados com base em dados ANEEL

        Em produção, isso consumiria API ANEEL em tempo real.
        Para MVP, usa valores estimados.

        Retorna: dict com tarifa_cde_ponta, tarifa_cde_fora_ponta, tarifa_ess
        """
        # TODO: Integração com API ANEEL quando disponível
        # Por enquanto, retorna valores hardcoded por subgrupo

        encargos = {
            "tarifa_cde_ponta": ContratoCUSDService.ENCARGOS_ESTIMADOS["CDE_ponta"],
            "tarifa_cde_fora_ponta": ContratoCUSDService.ENCARGOS_ESTIMADOS["CDE_fora_ponta"],
            "tarifa_ess": ContratoCUSDService.ENCARGOS_ESTIMADOS["ESS"],
        }

        # Ajustes por subgrupo (exemplo simplificado)
        if subgrupo in ["B1", "B2", "B3", "B4"]:
            # Baixa tensão: encargos reduzidos
            encargos["tarifa_cde_ponta"] *= 0.8
            encargos["tarifa_cde_fora_ponta"] *= 0.8

        return encargos

    @staticmethod
    def criar_contrato_cusd(
        db: Session,
        unidade_id: int,
        fornecedor_id: int,
        data_inicio,
        data_fim,
        demanda_ponta_kw: float,
        demanda_fora_ponta_kw: float,
        subgrupo_tarifario: str,
        tarifa_fio_ponta: float,
        tarifa_fio_fora_ponta: float,
        tensao_fornecimento: float,
        usuario_id: int,
        ip_address: str = None
    ) -> tuple[ContratoCUSDModel, list]:
        """
        Cria contrato CUSD com todas as validações RF1.2

        Retorna: (contrato_criado, lista_de_warnings)
        """
        erros = []
        warnings = []

        # Validação 1: Subgrupo tarifário (RF1.2)
        valido, msg = ContratoCUSDService.validar_subgrupo(subgrupo_tarifario)
        if not valido:
            erros.append(f"ERRO: {msg}")

        # Validação 2: Demandas (RF1.2)
        valido, msg = ContratoCUSDService.validar_demanda(demanda_ponta_kw, demanda_fora_ponta_kw)
        if not valido:
            erros.append(f"ERRO: {msg}")

        # Validação 3: Tarifas fio (RF1.2)
        valido, msg = ContratoCUSDService.validar_tarifas(tarifa_fio_ponta, tarifa_fio_fora_ponta)
        if not valido:
            if msg.startswith("AVISO"):
                warnings.append(msg)
            else:
                erros.append(f"ERRO: {msg}")

        # Validação 4: Tensão
        if tensao_fornecimento <= 0:
            erros.append("ERRO: Tensão de fornecimento deve ser maior que zero")

        # Validação 5: Data de início < data de fim
        if data_inicio >= data_fim:
            erros.append("ERRO: Data de início deve ser anterior à data de fim")

        # Se houver erros críticos, retorna
        if erros:
            raise ValueError(" | ".join(erros))

        # Calcular encargos ANEEL (RF1.2)
        encargos = ContratoCUSDService.calcular_encargos_aneel(
            subgrupo_tarifario, demanda_ponta_kw, demanda_fora_ponta_kw
        )

        # Criar contrato
        novo_contrato = ContratoCUSDModel(
            unidade_id=unidade_id,
            fornecedor_id=fornecedor_id,
            data_inicio=data_inicio,
            data_fim=data_fim,
            demanda_ponta_kw=demanda_ponta_kw,
            demanda_fora_ponta_kw=demanda_fora_ponta_kw,
            subgrupo_tarifario=subgrupo_tarifario,
            tarifa_fio_ponta=tarifa_fio_ponta,
            tarifa_fio_fora_ponta=tarifa_fio_fora_ponta,
            tensao_fornecimento=tensao_fornecimento,
            tarifa_cde_ponta=encargos["tarifa_cde_ponta"],
            tarifa_cde_fora_ponta=encargos["tarifa_cde_fora_ponta"],
            tarifa_ess=encargos["tarifa_ess"],
            status="Rascunho"
        )

        db.add(novo_contrato)
        db.flush()  # Obter ID

        # Registrar auditoria (RF1.2 + RF5.2)
        AuditoriaService.registrar_acao(
            db=db,
            entidade="ContratoCUSD",
            tipo_acao="Criação",
            id_entidade=novo_contrato.id,
            usuario_id=usuario_id,
            descricao=f"Contrato CUSD criado: {demanda_ponta_kw:.2f} kW (ponta), {demanda_fora_ponta_kw:.2f} kW (fora)",
            valores_novo=json.dumps({
                "tipo": "CUSD",
                "demanda_ponta": demanda_ponta_kw,
                "demanda_fora_ponta": demanda_fora_ponta_kw,
                "subgrupo": subgrupo_tarifario,
                "tarifa_fio_ponta": tarifa_fio_ponta,
                "tarifa_fio_fora_ponta": tarifa_fio_fora_ponta,
                "encargos": encargos
            }),
            endereco_ip=ip_address
        )

        db.commit()
        db.refresh(novo_contrato)

        return novo_contrato, warnings

    @staticmethod
    def gerar_alerta_desvio_demanda(db: Session, contrato: ContratoCUSDModel, demanda_medida_kw: float):
        """
        Gera alerta se demanda medida ultrapassar 95% do contratado
        RF1.5 + RF2.3: Alertas automáticos se ultrapassar 95% do contratado
        """
        # Validar contra demanda ponta
        threshold_ponta = contrato.demanda_ponta_kw * 0.95

        if demanda_medida_kw > threshold_ponta:
            alerta = AlertaModel(
                titulo=f"DESVIO: Demanda ponta ultrapassando limite",
                mensagem=f"Demanda medida ({demanda_medida_kw:.2f} kW) está acima de 95% do contratado ({contrato.demanda_ponta_kw:.2f} kW). Possível exposição ao PLD.",
                tipo="Desvio",
                contrato_id=contrato.id,
                lido=False
            )
            db.add(alerta)
            db.commit()

            return True

        return False


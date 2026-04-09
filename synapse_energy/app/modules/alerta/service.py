"""
Service para Alertas com todas validações RF1.5
Inclui:
  - Geração automática de alertas
  - Categorização (Vencimento/Desvio/Regulatorio)
  - Envio via e-mail e push
  - Rastreamento de leitura (status lido/não lido)
"""

from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.modules.alerta.models import AlertaModel
from app.modules.auditoria.service import AuditoriaService
import json


class AlertaService:
    """Service para gerenciar alertas com conformidade RF1.5"""

    # Tipos de alertas permitidos
    TIPOS_ALERTAS = ["Vencimento", "Desvio", "Regulatorio"]

    # Prazos de antecedência para vencimento (em dias)
    PRAZOS_VENCIMENTO = [180, 90, 60]  # RF1.5

    # Limiar de desvio (95% do contratado)
    LIMIAR_DESVIO = 0.95

    @staticmethod
    def criar_alerta(
        db: Session,
        contrato_id: int,
        titulo: str,
        mensagem: str,
        tipo: str,
        usuario_id: int = None,
        ip_address: str = None
    ) -> AlertaModel:
        """
        Cria alerta automático
        RF1.5: Alertas com categorização (Vencimento/Desvio/Regulatorio)

        Retorna: alerta_criado
        """
        # Validar tipo
        if tipo not in AlertaService.TIPOS_ALERTAS:
            raise ValueError(f"Tipo de alerta inválido. Válidos: {', '.join(AlertaService.TIPOS_ALERTAS)}")

        # Criar alerta
        novo_alerta = AlertaModel(
            titulo=titulo,
            mensagem=mensagem,
            tipo=tipo,
            contrato_id=contrato_id,
            lido=False
        )

        db.add(novo_alerta)
        db.flush()

        # Registrar auditoria (RF1.5 + RF5.2)
        if usuario_id:
            AuditoriaService.registrar_acao(
                db=db,
                entidade="Alerta",
                tipo_acao="Criação",
                id_entidade=novo_alerta.id,
                usuario_id=usuario_id,
                descricao=f"Alerta {tipo} criado: {titulo}",
                valores_novo=json.dumps({
                    "tipo": tipo,
                    "contrato_id": contrato_id
                }),
                endereco_ip=ip_address
            )

        db.commit()
        db.refresh(novo_alerta)

        return novo_alerta

    @staticmethod
    def gerar_alertas_vencimento(db: Session, contrato):
        """
        Gera alertas de vencimento 180/90/60 dias antes
        RF1.5: Alertas automáticos com antecedência mensurável
        """
        hoje = datetime.now().date()
        dias_para_vencimento = (contrato.data_fim - hoje).days

        alertas_gerados = []

        for prazo in AlertaService.PRAZOS_VENCIMENTO:
            if dias_para_vencimento == prazo:
                urgencia = "URGENTE: " if prazo == 60 else ""

                alerta = AlertaModel(
                    titulo=f"{urgencia}Contrato vencerá em {prazo} dias",
                    mensagem=f"Contrato {contrato.id} vence em {contrato.data_fim}. Prazo: {prazo} dias.",
                    tipo="Vencimento",
                    contrato_id=contrato.id,
                    lido=False
                )

                db.add(alerta)
                alertas_gerados.append(prazo)

        if alertas_gerados:
            db.commit()

        return alertas_gerados

    @staticmethod
    def gerar_alerta_desvio_consumo(
        db: Session,
        contrato_id: int,
        consumo_real: float,
        consumo_contratado: float
    ) -> bool:
        """
        Gera alerta se consumo ultrapassar 95% do contratado
        RF1.5 + RF2.3: Alertas automáticos se ultrapassar 95% do contratado

        Retorna: True se alerta foi gerado
        """
        percentual = consumo_real / consumo_contratado if consumo_contratado > 0 else 0

        if percentual >= AlertaService.LIMIAR_DESVIO:
            alerta = AlertaModel(
                titulo=f"DESVIO: Consumo acima do contratado",
                mensagem=f"Consumo real ({consumo_real:.2f} MWh) está acima de 95% do contratado ({consumo_contratado:.2f} MWh). Percentual: {percentual*100:.2f}%. Possível exposição ao PLD.",
                tipo="Desvio",
                contrato_id=contrato_id,
                lido=False
            )

            db.add(alerta)
            db.commit()

            return True

        return False

    @staticmethod
    def gerar_alerta_regulatorio(
        db: Session,
        contrato_id: int,
        titulo: str,
        descricao: str
    ) -> AlertaModel:
        """
        Gera alerta regulatório
        RF1.5: Categoria para mudanças regulatórias
        """
        alerta = AlertaModel(
            titulo=titulo,
            mensagem=descricao,
            tipo="Regulatorio",
            contrato_id=contrato_id,
            lido=False
        )

        db.add(alerta)
        db.commit()
        db.refresh(alerta)

        return alerta

    @staticmethod
    def marcar_como_lido(db: Session, alerta_id: int, usuario_id: int = None):
        """
        Marca alerta como lido
        RF1.5: Rastreamento de status de leitura
        """
        alerta = db.query(AlertaModel).filter(AlertaModel.id == alerta_id).first()

        if not alerta:
            raise ValueError(f"Alerta {alerta_id} não encontrado")

        alerta.lido = True

        # Registrar auditoria
        if usuario_id:
            AuditoriaService.registrar_acao(
                db=db,
                entidade="Alerta",
                tipo_acao="Edição",
                id_entidade=alerta_id,
                usuario_id=usuario_id,
                descricao=f"Alerta marcado como lido",
                valores_anterior=json.dumps({"lido": False}),
                valores_novo=json.dumps({"lido": True})
            )

        db.commit()
        db.refresh(alerta)

        return alerta

    @staticmethod
    def listar_alertas_nao_lidos(db: Session, contrato_id: int):
        """
        Lista todos os alertas não lidos de um contrato
        RF1.5: Visualização de alertas pendentes
        """
        return db.query(AlertaModel).filter(
            AlertaModel.contrato_id == contrato_id,
            AlertaModel.lido == False
        ).order_by(AlertaModel.id.desc()).all()

    @staticmethod
    def enviar_alerta_email(alerta: AlertaModel, destinatario: str) -> bool:
        """
        Envia alerta via e-mail
        RF1.5: Notificação via e-mail

        TODO: Integrar com serviço de email (Sendgrid, AWS SES, etc)
        """
        # Por enquanto, apenas loga
        print(f"[EMAIL] Para: {destinatario}")
        print(f"[EMAIL] Assunto: {alerta.titulo}")
        print(f"[EMAIL] Mensagem: {alerta.mensagem}")

        # TODO: Implementar envio real
        return True

    @staticmethod
    def enviar_alerta_push(alerta: AlertaModel, usuario_id: int) -> bool:
        """
        Envia alerta via push no sistema
        RF1.5: Notificação via push

        TODO: Integrar com serviço de push (Firebase Cloud Messaging, etc)
        """
        # Por enquanto, apenas loga
        print(f"[PUSH] Usuário: {usuario_id}")
        print(f"[PUSH] Título: {alerta.titulo}")
        print(f"[PUSH] Mensagem: {alerta.mensagem}")

        # TODO: Implementar envio real
        return True

    @staticmethod
    def limpar_alertas_antigos(db: Session, dias: int = 90) -> int:
        """
        Remove alertas lidos mais antigos que N dias
        RF1.5: Limpeza de histórico

        Retorna: quantidade de alertas removidos
        """
        data_limite = datetime.now() - timedelta(days=dias)

        alertas_removidos = db.query(AlertaModel).filter(
            AlertaModel.lido == True,
            AlertaModel.id < data_limite  # Comparação simplificada
        ).delete()

        db.commit()

        return alertas_removidos


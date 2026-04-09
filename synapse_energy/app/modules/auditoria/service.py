from sqlalchemy.orm import Session
from app.modules.auditoria.models import AuditoriaModel
from app.modules.auditoria.schemas import AuditoriaCreate


class AuditoriaService:
    """Serviço para operações de auditoria."""

    @staticmethod
    def registrar_acao(
        db: Session,
        entidade: str,
        tipo_acao: str,
        id_entidade: int,
        usuario_id: int,
        descricao: str = None,
        valores_anterior: str = None,
        valores_novo: str = None,
        endereco_ip: str = None
    ) -> AuditoriaModel:
        """
        Registra uma ação de auditoria.

        Args:
            db: Sessão do banco
            entidade: Nome da entidade (ex: "Contrato", "Proposta")
            tipo_acao: Tipo de ação (ex: "Criação", "Edição", "Exclusão")
            id_entidade: ID da entidade afetada
            usuario_id: ID do usuário que executou a ação
            descricao: Descrição opcional da ação
            valores_anterior: JSON com valores antes da alteração
            valores_novo: JSON com valores após alteração
            endereco_ip: IP do cliente (para rastreamento)

        Returns:
            AuditoriaModel criado
        """
        # Criar registro de auditoria
        db_auditoria = AuditoriaModel(
            entidade=entidade,
            tipo_acao=tipo_acao,
            id_entidade=id_entidade,
            usuario_id=usuario_id,
            descricao=descricao,
            valores_anterior=valores_anterior,
            valores_novo=valores_novo,
            endereco_ip=endereco_ip
        )

        db.add(db_auditoria)
        db.commit()
        db.refresh(db_auditoria)

        return db_auditoria


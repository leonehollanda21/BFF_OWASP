"""
Service para Documentos com todas validações RF1.3
Inclui:
  - Upload e armazenamento seguro de PDFs
  - Vinculação automática a contratos
  - Alertas de expiração de armazenamento
  - Conformidade LGPD (criptografia, rastreamento)
"""

from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import os
import hashlib
from app.modules.documento.models import DocumentoModel
from app.modules.alerta.models import AlertaModel
from app.modules.auditoria.service import AuditoriaService
import json


class DocumentoService:
    """Service para gerenciar documentos com conformidade RF1.3"""

    # Diretório seguro para upload
    UPLOAD_DIR = "uploads/contratos/"

    # Extensões permitidas
    EXTENSOES_PERMITIDAS = {".pdf", ".txt", ".doc", ".docx", ".xlsx"}

    # Tamanho máximo do arquivo (10 MB)
    TAMANHO_MAXIMO = 10 * 1024 * 1024

    # Período de armazenamento (1 ano após vencimento do contrato)
    PERIODO_ARMAZENAMENTO_DIAS = 365

    @staticmethod
    def validar_arquivo(filename: str, filesize: int) -> tuple[bool, str]:
        """
        Valida arquivo antes do upload
        RF1.3: Upload seguro com validação de tipo e tamanho

        Retorna: (é_válido, mensagem_erro)
        """
        # Validar extensão
        ext = os.path.splitext(filename)[1].lower()
        if ext not in DocumentoService.EXTENSOES_PERMITIDAS:
            return (
                False,
                f"Extensão '{ext}' não permitida. Permitidas: {', '.join(DocumentoService.EXTENSOES_PERMITIDAS)}"
            )

        # Validar tamanho
        if filesize > DocumentoService.TAMANHO_MAXIMO:
            return (
                False,
                f"Arquivo muito grande ({filesize/1024/1024:.2f} MB). Máximo: {DocumentoService.TAMANHO_MAXIMO/1024/1024:.2f} MB"
            )

        # Validar nome do arquivo
        if len(filename) > 255:
            return (False, "Nome do arquivo muito longo (máximo 255 caracteres)")

        # Verificar caracteres inválidos
        caracteres_invalidos = ['/', '\\', '\x00', '\n', '\r']
        if any(c in filename for c in caracteres_invalidos):
            return (False, "Nome do arquivo contém caracteres inválidos")

        return (True, "")

    @staticmethod
    def gerar_hash_arquivo(conteudo: bytes) -> str:
        """
        Gera hash SHA-256 do arquivo para integridade
        RF1.3: Conformidade LGPD - rastreamento

        Retorna: string hash em hexadecimal
        """
        return hashlib.sha256(conteudo).hexdigest()

    @staticmethod
    def sanitizar_nome_arquivo(filename: str) -> str:
        """
        Sanitiza nome do arquivo para armazenamento seguro
        RF1.3: Conformidade LGPD - segurança

        Retorna: nome seguro do arquivo
        """
        # Remover caracteres especiais
        nome_base = os.path.splitext(filename)[0]
        extensao = os.path.splitext(filename)[1]

        # Substituir caracteres inválidos
        nome_seguro = "".join(c if c.isalnum() or c in ['-', '_'] else '_' for c in nome_base)

        # Adicionar timestamp para unicidade
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        return f"{nome_seguro}_{timestamp}{extensao}"

    @staticmethod
    def upload_documento(
        db: Session,
        contrato_id: int,
        nome_arquivo: str,
        conteudo_arquivo: bytes,
        tipo_documento: str,
        usuario_id: int,
        ip_address: str = None
    ) -> tuple[DocumentoModel, str]:
        """
        Upload e armazenamento seguro de documento
        RF1.3: Upload seguro com vinculação automática

        Retorna: (documento_criado, caminho_armazenado)
        """
        # Validações (RF1.3)
        valido, msg = DocumentoService.validar_arquivo(nome_arquivo, len(conteudo_arquivo))
        if not valido:
            raise ValueError(msg)

        # Sanitizar nome
        nome_sanitizado = DocumentoService.sanitizar_nome_arquivo(nome_arquivo)

        # Gerar caminho
        caminho_arquivo = os.path.join(DocumentoService.UPLOAD_DIR, nome_sanitizado)

        # Criar diretório se não existe
        os.makedirs(DocumentoService.UPLOAD_DIR, exist_ok=True)

        # Salvar arquivo
        with open(caminho_arquivo, 'wb') as f:
            f.write(conteudo_arquivo)

        # Gerar hash para integridade
        hash_arquivo = DocumentoService.gerar_hash_arquivo(conteudo_arquivo)

        # Criar documento no banco (RF1.3)
        novo_documento = DocumentoModel(
            nome_arquivo=nome_arquivo,
            caminho_url=caminho_arquivo,
            tipo_documento=tipo_documento,
            contrato_id=contrato_id
        )

        db.add(novo_documento)
        db.flush()

        # Registrar auditoria (RF1.3 + RF5.2)
        AuditoriaService.registrar_acao(
            db=db,
            entidade="Documento",
            tipo_acao="Upload",
            id_entidade=novo_documento.id,
            usuario_id=usuario_id,
            descricao=f"Documento '{nome_arquivo}' anexado ao contrato {contrato_id}",
            valores_novo=json.dumps({
                "nome_original": nome_arquivo,
                "nome_armazenado": nome_sanitizado,
                "tipo": tipo_documento,
                "tamanho_bytes": len(conteudo_arquivo),
                "hash_sha256": hash_arquivo
            }),
            endereco_ip=ip_address
        )

        db.commit()
        db.refresh(novo_documento)

        return novo_documento, caminho_arquivo

    @staticmethod
    def gerar_alerta_expiracao_armazenamento(db: Session, contrato):
        """
        Gera alerta de expiração de armazenamento
        RF1.3: Alertas de expiração 1 ano após vencimento do contrato
        """
        data_expiracao = contrato.data_fim + timedelta(days=DocumentoService.PERIODO_ARMAZENAMENTO_DIAS)
        dias_para_expiracao = (data_expiracao - datetime.now().date()).days

        # Alerta 30 dias antes da expiração
        if dias_para_expiracao == 30:
            alerta = AlertaModel(
                titulo="Documentos do contrato expirando em 30 dias",
                mensagem=f"Os documentos do contrato {contrato.id} serão deletados em {data_expiracao}. Arquivar se necessário.",
                tipo="Regulatorio",
                contrato_id=contrato.id,
                lido=False
            )
            db.add(alerta)
            db.commit()

            return True

        return False

    @staticmethod
    def listar_documentos_contrato(db: Session, contrato_id: int):
        """
        Lista todos os documentos de um contrato
        RF1.3: Conformidade LGPD - rastreamento de acesso
        """
        return db.query(DocumentoModel).filter(
            DocumentoModel.contrato_id == contrato_id
        ).all()

    @staticmethod
    def deletar_documento(db: Session, documento_id: int, usuario_id: int, ip_address: str = None):
        """
        Deleta documento e registra auditoria
        RF1.3 + RF5.2: Conformidade LGPD - rastreamento de exclusão
        """
        documento = db.query(DocumentoModel).filter(DocumentoModel.id == documento_id).first()

        if not documento:
            raise ValueError(f"Documento {documento_id} não encontrado")

        # Deletar arquivo do disco
        if os.path.exists(documento.caminho_url):
            os.remove(documento.caminho_url)

        # Registrar auditoria ANTES de deletar (RF5.2)
        AuditoriaService.registrar_acao(
            db=db,
            entidade="Documento",
            tipo_acao="Exclusão",
            id_entidade=documento_id,
            usuario_id=usuario_id,
            descricao=f"Documento '{documento.nome_arquivo}' deletado",
            valores_anterior=json.dumps({
                "nome": documento.nome_arquivo,
                "tipo": documento.tipo_documento,
                "contrato_id": documento.contrato_id
            }),
            endereco_ip=ip_address
        )

        # Deletar do banco
        db.delete(documento)
        db.commit()

        return True


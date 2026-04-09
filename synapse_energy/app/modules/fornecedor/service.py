"""
Service para Fornecedores com todas validações RF1.4
Inclui:
  - Validação de CNPJ via API Receita Federal
  - Cadastro com status de homologação
  - Histórico de propostas
  - Rastreamento de conformidade
"""

from sqlalchemy.orm import Session
from datetime import datetime
import re
import json
from app.modules.fornecedor.models import FornecedorModel
from app.modules.auditoria.service import AuditoriaService


class FornecedorService:
    """Service para gerenciar fornecedores com conformidade RF1.4"""

    @staticmethod
    def validar_cnpj(cnpj: str) -> tuple[bool, str]:
        """
        Valida formato de CNPJ
        RF1.4: CNPJ deve ser válido (formato e dígitos verificadores)

        Retorna: (é_válido, mensagem_erro)
        """
        # Remove caracteres não numéricos
        cnpj_limpo = re.sub(r'\D', '', cnpj)

        # Verifica tamanho
        if len(cnpj_limpo) != 14:
            return (False, "CNPJ deve ter 14 dígitos")

        # Verifica se não é sequência repetida
        if len(set(cnpj_limpo)) == 1:
            return (False, "CNPJ inválido (sequência repetida)")

        # Calcula primeiro dígito verificador
        sequencia = "5432987654321"
        soma = sum(int(cnpj_limpo[i]) * int(sequencia[i]) for i in range(12))
        resto = soma % 11
        dv1 = 0 if resto < 2 else 11 - resto

        if int(cnpj_limpo[12]) != dv1:
            return (False, "CNPJ inválido (primeiro dígito verificador)")

        # Calcula segundo dígito verificador
        sequencia = "6543298765432"
        soma = sum(int(cnpj_limpo[i]) * int(sequencia[i]) for i in range(13))
        resto = soma % 11
        dv2 = 0 if resto < 2 else 11 - resto

        if int(cnpj_limpo[13]) != dv2:
            return (False, "CNPJ inválido (segundo dígito verificador)")

        return (True, "")

    @staticmethod
    def validar_contato(email: str = None, telefone: str = None) -> tuple[bool, str]:
        """
        Valida informações de contato
        RF1.4: Email e telefone devem ter formato válido

        Retorna: (é_válido, mensagem_erro)
        """
        if email and not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            return (False, "Email inválido")

        if telefone:
            telefone_limpo = re.sub(r'\D', '', telefone)
            if len(telefone_limpo) < 10:
                return (False, "Telefone deve ter ao menos 10 dígitos")

        return (True, "")

    @staticmethod
    def validar_cnpj_receita_federal(cnpj: str) -> tuple[bool, str]:
        """
        Valida CNPJ via API Receita Federal (mock em desenvolvimento)
        RF1.4: Validação externa garante integridade de dados

        TODO: Integrar com API real da Receita Federal

        Retorna: (é_válido, mensagem_erro)
        """
        # Por enquanto, apenas valida o formato
        # Em produção, consumiria: https://www.receitafederal.gov.br/

        valido, msg = FornecedorService.validar_cnpj(cnpj)
        if not valido:
            return (False, msg)

        # TODO: Adicionar validação contra API Receita Federal
        # Para MVP, assume como válido se passou no formato

        return (True, "")

    @staticmethod
    def criar_fornecedor(
        db: Session,
        empresa_id: int,
        razao_social: str,
        cnpj: str,
        tipo: str,
        contato_nome: str = None,
        contato_email: str = None,
        contato_telefone: str = None,
        usuario_id: int = None,
        ip_address: str = None
    ) -> tuple[FornecedorModel, list]:
        """
        Cria fornecedor com todas as validações RF1.4

        Retorna: (fornecedor_criado, lista_de_warnings)
        """
        erros = []
        warnings = []

        # Validação 1: CNPJ (RF1.4)
        valido, msg = FornecedorService.validar_cnpj_receita_federal(cnpj)
        if not valido:
            erros.append(f"ERRO: {msg}")

        # Validação 2: Contato (RF1.4)
        valido, msg = FornecedorService.validar_contato(contato_email, contato_telefone)
        if not valido:
            erros.append(f"ERRO: {msg}")

        # Validação 3: Tipo (RF1.4)
        tipos_validos = ["Distribuidora", "Comercializadora"]
        if tipo not in tipos_validos:
            erros.append(f"ERRO: Tipo deve ser um de: {', '.join(tipos_validos)}")

        # Se houver erros críticos, retorna
        if erros:
            raise ValueError(" | ".join(erros))

        # Avisos
        if not contato_email or not contato_telefone:
            warnings.append("AVISO: Email ou telefone não preenchido - dificulta comunicação")

        # Criar fornecedor
        novo_fornecedor = FornecedorModel(
            empresa_id=empresa_id,
            razao_social=razao_social,
            cnpj=cnpj,
            tipo=tipo,
            contato_nome=contato_nome,
            contato_email=contato_email,
            contato_telefone=contato_telefone,
            status_homologacao="Pendente"  # (RF1.4) Novo fornecedor começa como pendente
        )

        db.add(novo_fornecedor)
        db.flush()

        # Registrar auditoria (RF1.4 + RF5.2)
        if usuario_id:
            AuditoriaService.registrar_acao(
                db=db,
                entidade="Fornecedor",
                tipo_acao="Criação",
                id_entidade=novo_fornecedor.id,
                usuario_id=usuario_id,
                descricao=f"Fornecedor cadastrado: {razao_social} ({tipo})",
                valores_novo=json.dumps({
                    "razao_social": razao_social,
                    "cnpj": cnpj,
                    "tipo": tipo,
                    "status_homologacao": "Pendente"
                }),
                endereco_ip=ip_address
            )

        db.commit()
        db.refresh(novo_fornecedor)

        return novo_fornecedor, warnings

    @staticmethod
    def homologar_fornecedor(
        db: Session,
        fornecedor_id: int,
        usuario_id: int = None,
        ip_address: str = None
    ) -> FornecedorModel:
        """
        Aprova fornecedor para envio de propostas
        RF1.4: Histórico de propostas vinculado a status de homologação
        """
        fornecedor = db.query(FornecedorModel).filter(FornecedorModel.id == fornecedor_id).first()

        if not fornecedor:
            raise ValueError(f"Fornecedor {fornecedor_id} não encontrado")

        status_anterior = fornecedor.status_homologacao
        fornecedor.status_homologacao = "Aprovado"

        # Registrar auditoria
        if usuario_id:
            AuditoriaService.registrar_acao(
                db=db,
                entidade="Fornecedor",
                tipo_acao="Edição",
                id_entidade=fornecedor_id,
                usuario_id=usuario_id,
                descricao=f"Fornecedor homologado: {fornecedor.razao_social}",
                valores_anterior=json.dumps({"status_homologacao": status_anterior}),
                valores_novo=json.dumps({"status_homologacao": "Aprovado"}),
                endereco_ip=ip_address
            )

        db.commit()
        db.refresh(fornecedor)

        return fornecedor

    @staticmethod
    def rejeitar_fornecedor(
        db: Session,
        fornecedor_id: int,
        motivo: str = None,
        usuario_id: int = None,
        ip_address: str = None
    ) -> FornecedorModel:
        """
        Rejeita fornecedor (não pode enviar propostas)
        RF1.4: Controle de homologação para segurança
        """
        fornecedor = db.query(FornecedorModel).filter(FornecedorModel.id == fornecedor_id).first()

        if not fornecedor:
            raise ValueError(f"Fornecedor {fornecedor_id} não encontrado")

        status_anterior = fornecedor.status_homologacao
        fornecedor.status_homologacao = "Reprovado"

        # Registrar auditoria
        if usuario_id:
            AuditoriaService.registrar_acao(
                db=db,
                entidade="Fornecedor",
                tipo_acao="Edição",
                id_entidade=fornecedor_id,
                usuario_id=usuario_id,
                descricao=f"Fornecedor rejeitado: {fornecedor.razao_social}. Motivo: {motivo}",
                valores_anterior=json.dumps({"status_homologacao": status_anterior}),
                valores_novo=json.dumps({"status_homologacao": "Reprovado"}),
                endereco_ip=ip_address
            )

        db.commit()
        db.refresh(fornecedor)

        return fornecedor

    @staticmethod
    def listar_historico_propostas(db: Session, fornecedor_id: int):
        """
        Lista todas as propostas de um fornecedor
        RF1.4: Histórico de propostas para avaliação de confiabilidade
        """
        fornecedor = db.query(FornecedorModel).filter(FornecedorModel.id == fornecedor_id).first()

        if not fornecedor:
            raise ValueError(f"Fornecedor {fornecedor_id} não encontrado")

        return fornecedor.propostas

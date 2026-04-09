import hashlib
import logging

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt  # Precisará de: pip install "python-jose[cryptography]"
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import OAuth2PasswordBearer, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from passlib.context import CryptContext

from app.core.database import get_db
from app.modules.usuario.enums import PerfilEnum
from app.modules.usuario.models import UsuarioModel
from app.modules.unidadeConsumidora.models import UnidadeConsumidoraModel

logger = logging.getLogger("synapse")

import os
from dotenv import load_dotenv

load_dotenv()

# Configurações do JWT (Em produção, use variáveis de ambiente)
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "sua_chave_secreta_super_segura_e_longa_aqui")
ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 24)))


# Configuração para Hashing de senha
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTPBearer valida o header Authorization: Bearer <token>
# Obs: auto_error=True => FastAPI devolve 403 se não vier credencial.
# Preferimos 401 para flows de auth, então normalizamos abaixo.
security = HTTPBearer(auto_error=False)

# URL correta do login (prefixo /api)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/usuarios/login")


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Aplica o SHA-256 antes de verificar com o bcrypt para manter
    consistência com o cadastro (limite de 72 bytes).
    """
    senha_pre_hash = hashlib.sha256(plain_password.encode('utf-8')).hexdigest()
    return pwd_context.verify(senha_pre_hash, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
        request: Request,
        auth: HTTPAuthorizationCredentials | None = Depends(security),
        db: Session = Depends(get_db)
) -> UsuarioModel:
    """Resolve o usuário logado a partir do JWT.

    Loga cada etapa do auth para facilitar debug (BFF/proxy).
    """

    request_id = getattr(request.state, "request_id", None)

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido, ausente ou expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # 1) Header Bearer
    if auth is None or not auth.credentials:
        logger.warning(
            "AUTH missing_bearer request_id=%s path=%s auth_header_present=%s",
            request_id,
            request.url.path,
            auth is not None,
        )
        raise credentials_exception

    token = auth.credentials
    logger.info(
        "AUTH bearer_received request_id=%s path=%s token_len=%s",
        request_id,
        request.url.path,
        len(token) if token else 0,
    )

    # 2) Decode JWT
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("id")
        sub = payload.get("sub")
        perfil = payload.get("perfil")

        logger.info(
            "AUTH jwt_decoded request_id=%s user_id=%s sub=%s perfil=%s",
            request_id,
            user_id,
            sub,
            perfil,
        )

        if not isinstance(user_id, int):
            logger.warning("AUTH invalid_payload request_id=%s payload_id=%s", request_id, user_id)
            raise credentials_exception

    except JWTError as e:
        logger.warning("AUTH jwt_error request_id=%s err=%s", request_id, repr(e))
        raise credentials_exception

    # 3) Fetch user no BD
    try:
        user = db.query(UsuarioModel).filter(UsuarioModel.id == user_id).first()
    except Exception as e:
        # Aqui é o ponto que costuma "morrer" quando o schema do banco não bate com o model.
        logger.exception(
            "AUTH db_query_error request_id=%s user_id=%s err=%s",
            request_id,
            user_id,
            repr(e),
        )
        raise credentials_exception

    if user is None:
        logger.warning("AUTH user_not_found request_id=%s user_id=%s", request_id, user_id)
        raise credentials_exception

    logger.info("AUTH success request_id=%s user_id=%s email=%s perfil=%s", request_id, user.id, user.email, user.perfil)
    return user


class RoleChecker:
    def __init__(self, allowed_roles: list[PerfilEnum]):
        self.allowed_roles = allowed_roles

    def __call__(self, user: UsuarioModel = Depends(get_current_user)):
        if user.perfil not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Você não tem permissão para realizar esta operação."
            )
        return user


def verificar_acesso_unidade(db: Session, unidade_id: int, usuario: UsuarioModel):

    unidade = db.query(UnidadeConsumidoraModel).filter(UnidadeConsumidoraModel.id == unidade_id).first()

    if not unidade:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unidade consumidora não encontrada."
        )

    if usuario.perfil == PerfilEnum.ADMIN:
        return unidade

    if unidade.empresa_id != usuario.empresa_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso negado: Esta unidade não pertence à sua empresa."
        )

    return unidade

validar_gestor = RoleChecker([PerfilEnum.GESTOR, PerfilEnum.ADMIN])

validar_analista = RoleChecker([PerfilEnum.ANALISTA, PerfilEnum.ADMIN])

validar_fornecedor = RoleChecker([PerfilEnum.FORNECEDOR])
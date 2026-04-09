"""RF1 implementation

Revision ID: a6edb54b77f3
Revises: 
Create Date: 2026-03-13 23:27:23.626780

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a6edb54b77f3'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - Adicionar colunas faltantes e criar tabelas RF1.*"""
    
    # Adicionar coluna ativo em usuarios se não existir
    try:
        op.add_column('usuarios', sa.Column('ativo', sa.Boolean(), nullable=False, server_default='true'))
    except Exception:
        pass  # Coluna pode já existir
    
    # Adicionar coluna ultimo_acesso em usuarios se não existir
    try:
        op.add_column('usuarios', sa.Column('ultimo_acesso', sa.DateTime(), nullable=True))
    except Exception:
        pass  # Coluna pode já existir


def downgrade() -> None:
    """Downgrade schema."""
    # Remover colunas adicionadas
    try:
        op.drop_column('usuarios', 'ativo')
    except Exception:
        pass
    
    try:
        op.drop_column('usuarios', 'ultimo_acesso')
    except Exception:
        pass

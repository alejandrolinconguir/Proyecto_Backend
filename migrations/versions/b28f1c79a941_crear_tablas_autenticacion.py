"""Crear tablas de autenticacion y sesiones

Revision ID: b28f1c79a941
Revises: a108da381556
Create Date: 2026-11-28 13:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b28f1c79a941'
down_revision: Union[str, Sequence[str], None] = 'a108da381556'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Tabla de usuarios
    op.create_table(
        'usuarios',
        sa.Column('id_usuario', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=254), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('activo', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('es_admin', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('token_version', sa.Integer(), server_default=sa.text('1'), nullable=False),
        sa.Column('intentos_fallidos', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('bloqueado_hasta', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id_usuario'),
    )
    op.create_index(op.f('ix_usuarios_email'), 'usuarios', ['email'], unique=True)

    # 2. Tabla de refresh tokens (rotación y familias)
    op.create_table(
        'refresh_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('id_usuario', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('familia_id', sa.String(length=64), nullable=False),
        sa.Column('expira_en', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revocado_en', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['id_usuario'], ['usuarios.id_usuario'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_refresh_tokens_familia_id'), 'refresh_tokens', ['familia_id'], unique=False)
    op.create_index(op.f('ix_refresh_tokens_id_usuario'), 'refresh_tokens', ['id_usuario'], unique=False)
    op.create_index(op.f('ix_refresh_tokens_token_hash'), 'refresh_tokens', ['token_hash'], unique=True)

    # 3. Tabla de tokens de recuperación de contraseña (uniuso)
    op.create_table(
        'tokens_recuperacion',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('id_usuario', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('expira_en', sa.DateTime(timezone=True), nullable=False),
        sa.Column('usado', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.ForeignKeyConstraint(['id_usuario'], ['usuarios.id_usuario'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_tokens_recuperacion_id_usuario'), 'tokens_recuperacion', ['id_usuario'], unique=False)
    op.create_index(op.f('ix_tokens_recuperacion_token_hash'), 'tokens_recuperacion', ['token_hash'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_tokens_recuperacion_token_hash'), table_name='tokens_recuperacion')
    op.drop_index(op.f('ix_tokens_recuperacion_id_usuario'), table_name='tokens_recuperacion')
    op.drop_table('tokens_recuperacion')

    op.drop_index(op.f('ix_refresh_tokens_token_hash'), table_name='refresh_tokens')
    op.drop_index(op.f('ix_refresh_tokens_id_usuario'), table_name='refresh_tokens')
    op.drop_index(op.f('ix_refresh_tokens_familia_id'), table_name='refresh_tokens')
    op.drop_table('refresh_tokens')

    op.drop_index(op.f('ix_usuarios_email'), table_name='usuarios')
    op.drop_table('usuarios')

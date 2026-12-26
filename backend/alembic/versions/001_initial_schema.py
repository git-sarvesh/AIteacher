"""Initial schema migration.

This is the first migration, creating the base database schema.
Entity designs are subject to review and may be modified before final implementation.

Revision ID: 001
Revision Notes: Initial schema creation
"""

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None

from alembic import op
import sqlalchemy as sa


def upgrade():
    """Create initial database tables."""
    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=True),
        sa.Column('role_id', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.func.now()),
    )
    
    # Roles table
    op.create_table(
        'roles',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('name', sa.String(50), nullable=False, unique=True),
        sa.Column('permissions', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    
    # Students table
    op.create_table(
        'students',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('average_marks', sa.Float(), nullable=True),
        sa.Column('grade_level', sa.String(20), nullable=True),
        sa.Column('learning_style', sa.String(50), nullable=True),
        sa.Column('profile_data', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
    )
    
    # Teachers table
    op.create_table(
        'teachers',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('specialization', sa.String(200), nullable=True),
        sa.Column('biography', sa.Text(), nullable=True),
        sa.Column('max_concurrent_students', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
    )
    
    # Create indexes for future RLS compatibility
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_index('ix_users_role_id', 'users', ['role_id'])
    op.create_index('ix_students_user_id', 'students', ['user_id'])
    op.create_index('ix_teachers_user_id', 'teachers', ['user_id'])
    
    # Insert default roles
    op.bulk_insert(
        sa.table('roles', 
                 sa.column('name', sa.String), 
                 sa.column('permissions', sa.JSON)), 
        [
            {'name': 'student', 'permissions': {}},
            {'name': 'teacher', 'permissions': {}},
            {'name': 'admin', 'permissions': {}},
        ]
    )


def downgrade():
    """Drop all tables."""
    # Drop in reverse order to handle foreign keys
    op.drop_table('teachers')
    op.drop_table('students')
    op.drop_table('roles')
    op.drop_table('users')
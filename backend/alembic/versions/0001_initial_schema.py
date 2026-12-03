"""Initial schema: employees, sites, shifts and absences.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "employees",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "sites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("address", sa.String(250), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_table(
        "shifts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id", ondelete="SET NULL"), nullable=True),
        sa.Column("site_id", sa.Integer(), sa.ForeignKey("sites.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="planned"),
        sa.CheckConstraint("end_time > start_time", name="ck_shifts_end_after_start"),
        sa.CheckConstraint("status IN ('planned','in_progress','completed','unassigned')", name="ck_shifts_valid_status"),
    )
    op.create_index("ix_shifts_employee_time", "shifts", ["employee_id", "start_time", "end_time"])
    op.create_table(
        "absences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.String(40), nullable=False, server_default="sick"),
        sa.CheckConstraint("end_time > start_time", name="ck_absences_end_after_start"),
    )
    op.create_index("ix_absences_employee_time", "absences", ["employee_id", "start_time", "end_time"])


def downgrade():
    op.drop_index("ix_absences_employee_time", table_name="absences")
    op.drop_table("absences")
    op.drop_index("ix_shifts_employee_time", table_name="shifts")
    op.drop_table("shifts")
    op.drop_table("sites")
    op.drop_table("employees")

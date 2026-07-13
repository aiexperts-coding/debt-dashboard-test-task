"""Initial debt dashboard schema."""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_batch",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_name", sa.String(255), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("source_row_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="imported"),
        sa.UniqueConstraint("source_sha256", "snapshot_date", "is_synthetic", name="uq_import_batch_identity"),
    )
    op.create_index("ix_import_batch_source_sha256", "import_batch", ["source_sha256"])
    op.create_index("ix_import_batch_snapshot_date", "import_batch", ["snapshot_date"])
    op.create_index("ix_import_batch_is_synthetic", "import_batch", ["is_synthetic"])

    op.create_table(
        "debt_snapshot_fact",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("import_batch_id", sa.Integer(), sa.ForeignKey("import_batch.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("organization", sa.String(255), nullable=False),
        sa.Column("department", sa.String(255), nullable=False),
        sa.Column("team_path", sa.JSON(), nullable=False),
        sa.Column("manager", sa.String(255), nullable=False),
        sa.Column("counterparty", sa.String(255), nullable=False),
        sa.Column("contract", sa.Text(), nullable=False),
        sa.Column("document", sa.Text(), nullable=False),
        sa.Column("document_number", sa.String(255), nullable=False),
        sa.Column("document_date", sa.Date(), nullable=True),
        sa.Column("planned_due_date", sa.Date(), nullable=True),
        sa.Column("days_to_due", sa.Integer(), nullable=True),
        sa.Column("sales_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("debt_total", sa.Numeric(18, 2), nullable=False),
        sa.Column("overdue_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("days_overdue", sa.Integer(), nullable=True),
        sa.Column("our_debt", sa.Numeric(18, 2), nullable=False),
        sa.UniqueConstraint("import_batch_id", "source_row", name="uq_fact_source_row"),
    )
    for column in ("import_batch_id", "snapshot_date", "department", "counterparty", "document_number", "planned_due_date"):
        op.create_index(f"ix_debt_snapshot_fact_{column}", "debt_snapshot_fact", [column])


def downgrade() -> None:
    op.drop_table("debt_snapshot_fact")
    op.drop_table("import_batch")

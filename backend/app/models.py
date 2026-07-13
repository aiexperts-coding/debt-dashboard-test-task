from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ImportBatch(Base):
    __tablename__ = "import_batch"
    __table_args__ = (
        UniqueConstraint("source_sha256", "snapshot_date", "is_synthetic", name="uq_import_batch_identity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_name: Mapped[str] = mapped_column(String(255))
    source_sha256: Mapped[str] = mapped_column(String(64), index=True)
    snapshot_date: Mapped[date] = mapped_column(Date, index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    source_row_count: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(32), default="imported")

    facts: Mapped[list["DebtSnapshotFact"]] = relationship(
        back_populates="import_batch", cascade="all, delete-orphan"
    )


class DebtSnapshotFact(Base):
    __tablename__ = "debt_snapshot_fact"
    __table_args__ = (
        UniqueConstraint("import_batch_id", "source_row", name="uq_fact_source_row"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    import_batch_id: Mapped[int] = mapped_column(ForeignKey("import_batch.id", ondelete="CASCADE"), index=True)
    source_row: Mapped[int] = mapped_column(Integer)
    snapshot_date: Mapped[date] = mapped_column(Date, index=True)
    organization: Mapped[str] = mapped_column(String(255))
    department: Mapped[str] = mapped_column(String(255), index=True)
    team_path: Mapped[list[str]] = mapped_column(JSON, default=list)
    manager: Mapped[str] = mapped_column(String(255))
    counterparty: Mapped[str] = mapped_column(String(255), index=True)
    contract: Mapped[str] = mapped_column(Text)
    document: Mapped[str] = mapped_column(Text)
    document_number: Mapped[str] = mapped_column(String(255), index=True)
    document_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    planned_due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    days_to_due: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sales_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    debt_total: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    overdue_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    days_overdue: Mapped[int | None] = mapped_column(Integer, nullable=True)
    our_debt: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))

    import_batch: Mapped[ImportBatch] = relationship(back_populates="facts")

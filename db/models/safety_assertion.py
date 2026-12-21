from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, delete, event, insert, select
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.models.db_base import Base
from db.models.user import UserModel


class SafetyAssertionModel(Base):
    """A reusable, versioned statement of a safety condition or assumption."""
    __tablename__ = "safety_assertions"
    extend_existing = True

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    classification: Mapped[str] = mapped_column(String(64), nullable=False)
    rationale: Mapped[str] = mapped_column(Text(), nullable=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_by: Mapped["UserModel"] = relationship("UserModel", foreign_keys=[created_by_id])
    edited_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    edited_by: Mapped["UserModel"] = relationship("UserModel", foreign_keys=[edited_by_id])
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    def __init__(self, classification, rationale, created_by):
        self.classification, self.rationale = classification, rationale
        self.created_by = self.edited_by = created_by
        self.created_by_id = self.edited_by_id = created_by.id
        self.created_at = self.updated_at = datetime.now()

    def current_version(self, db_session):
        row = db_session.query(SafetyAssertionHistoryModel.version).filter(
            SafetyAssertionHistoryModel.assertion_id == self.id
        ).order_by(SafetyAssertionHistoryModel.version.desc()).first()
        return row[0] if row else 0

    def is_used(self, db_session):
        return db_session.query(SafetyAssertionWorkItemModel.id).filter(
            SafetyAssertionWorkItemModel.safety_assertion_id == self.id
        ).first() is not None

    def as_dict(self, full_data=False, db_session=None):
        result = {"id": self.id, "classification": self.classification,
                  "rationale": self.rationale, "created_by": self.created_by.username}
        if db_session is not None:
            result["version"] = self.current_version(db_session)
            result["used"] = self.is_used(db_session)
        if full_data:
            result["created_at"] = self.created_at.strftime(Base.dt_format_str)
            result["updated_at"] = self.updated_at.strftime(Base.dt_format_str)
        return result


@event.listens_for(SafetyAssertionModel, "after_insert")
def _safety_assertion_after_insert(mapper, connection, target):
    connection.execute(insert(SafetyAssertionHistoryModel).values(
        assertion_id=target.id, classification=target.classification,
        rationale=target.rationale, version=1, created_by_id=target.created_by_id,
        created_at=target.created_at))


@event.listens_for(SafetyAssertionModel, "after_update")
def _safety_assertion_after_update(mapper, connection, target):
    latest = connection.execute(select(SafetyAssertionHistoryModel.version).where(
        SafetyAssertionHistoryModel.assertion_id == target.id
    ).order_by(SafetyAssertionHistoryModel.version.desc()).limit(1)).first()
    if latest is not None:
        connection.execute(insert(SafetyAssertionHistoryModel).values(
            assertion_id=target.id, classification=target.classification,
            rationale=target.rationale, version=latest[0] + 1,
            created_by_id=target.edited_by_id, created_at=datetime.now()))


@event.listens_for(SafetyAssertionModel, "before_delete")
def _safety_assertion_before_delete(mapper, connection, target):
    connection.execute(delete(SafetyAssertionHistoryModel).where(
        SafetyAssertionHistoryModel.assertion_id == target.id))


class SafetyAssertionHistoryModel(Base):
    """Immutable snapshots of each saved assertion revision."""
    __tablename__ = "safety_assertions_history"
    __table_args__ = (
        UniqueConstraint("assertion_id", "version", name="uq_safety_assertion_version"),
    )
    extend_existing = True

    row_id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    assertion_id: Mapped[int] = mapped_column(Integer(), nullable=False, index=True)
    classification: Mapped[str] = mapped_column(String(64), nullable=False)
    rationale: Mapped[str] = mapped_column(Text(), nullable=False)
    version: Mapped[int] = mapped_column(Integer(), nullable=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_by: Mapped["UserModel"] = relationship("UserModel", foreign_keys=[created_by_id])
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class SafetyAssertionWorkItemModel(Base):
    """Immutable link to a particular assertion revision and work-item revision."""
    __tablename__ = "safety_assertion_work_item"
    __table_args__ = (UniqueConstraint(
        "safety_assertion_id", "safety_assertion_version", "work_item_type",
        "work_item_id", "work_item_version", name="uq_safety_assertion_work_item_revision"),)
    extend_existing = True

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    safety_assertion_id: Mapped[int] = mapped_column(
        ForeignKey("safety_assertions.id", ondelete="RESTRICT"), nullable=False, index=True)
    safety_assertion_version: Mapped[int] = mapped_column(Integer(), nullable=False)
    work_item_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    work_item_id: Mapped[int] = mapped_column(Integer(), nullable=False, index=True)
    work_item_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_by: Mapped["UserModel"] = relationship("UserModel", foreign_keys=[created_by_id])
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

    def as_dict(self):
        return {"id": self.id, "safety_assertion_id": self.safety_assertion_id,
                "safety_assertion_version": self.safety_assertion_version,
                "work_item_type": self.work_item_type, "work_item_id": self.work_item_id,
                "work_item_version": self.work_item_version, "created_by": self.created_by.username,
                "created_at": self.created_at.strftime(Base.dt_format_str)}

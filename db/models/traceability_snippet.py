from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, delete, event, insert, select
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.models.db_base import Base
from db.models.user import UserModel


class TraceabilitySnippetModel(Base):
    """A versioned section boundary belonging to a document traceability root."""
    __tablename__ = "traceability_snippets"
    extend_existing = True

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    api_id: Mapped[int] = mapped_column(ForeignKey("apis.id", ondelete="CASCADE"), nullable=False, index=True)
    root_id: Mapped[int] = mapped_column(
        ForeignKey("traceability_roots.id", ondelete="CASCADE"), nullable=False, index=True)
    section: Mapped[str] = mapped_column(String(), nullable=False, default="")
    offset: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_by: Mapped["UserModel"] = relationship("UserModel", foreign_keys=[created_by_id])
    edited_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    edited_by: Mapped["UserModel"] = relationship("UserModel", foreign_keys=[edited_by_id])
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now, nullable=False)

    def __init__(self, api_id, root_id, section, offset, user):
        self.api_id, self.root_id = api_id, root_id
        self.section, self.offset = section, offset
        self.created_by = self.edited_by = user
        self.created_by_id = self.edited_by_id = user.id
        self.created_at = self.updated_at = datetime.now()

    def current_version(self, db_session):
        row = db_session.query(TraceabilitySnippetHistoryModel.version).filter(
            TraceabilitySnippetHistoryModel.id == self.id
        ).order_by(TraceabilitySnippetHistoryModel.version.desc()).first()
        return row[0] if row else 0

    def as_dict(self, db_session=None, full_data=False):
        result = {
            "id": self.id, "api_id": self.api_id, "root_id": self.root_id,
            "section": self.section, "offset": self.offset,
            "created_by": self.created_by.username,
        }
        if db_session is not None:
            result["version"] = self.current_version(db_session)
        if full_data:
            result["created_at"] = self.created_at.strftime(Base.dt_format_str)
            result["updated_at"] = self.updated_at.strftime(Base.dt_format_str)
        return result


@event.listens_for(TraceabilitySnippetModel, "after_insert")
def _snippet_after_insert(mapper, connection, target):
    connection.execute(insert(TraceabilitySnippetHistoryModel).values(
        id=target.id, api_id=target.api_id, root_id=target.root_id,
        section=target.section, offset=target.offset,
        created_by_id=target.created_by_id, edited_by_id=target.edited_by_id,
        version=1, created_at=target.created_at, updated_at=target.updated_at,
    ))


@event.listens_for(TraceabilitySnippetModel, "after_update")
def _snippet_after_update(mapper, connection, target):
    latest = connection.execute(select(TraceabilitySnippetHistoryModel.version).where(
        TraceabilitySnippetHistoryModel.id == target.id
    ).order_by(TraceabilitySnippetHistoryModel.version.desc()).limit(1)).first()
    if latest is not None:
        connection.execute(insert(TraceabilitySnippetHistoryModel).values(
            id=target.id, api_id=target.api_id, root_id=target.root_id,
            section=target.section, offset=target.offset,
            created_by_id=target.created_by_id, edited_by_id=target.edited_by_id,
            version=latest[0] + 1, created_at=target.created_at, updated_at=target.updated_at,
        ))


@event.listens_for(TraceabilitySnippetModel, "before_delete")
def _snippet_before_delete(mapper, connection, target):
    connection.execute(delete(TraceabilitySnippetHistoryModel).where(
        TraceabilitySnippetHistoryModel.id == target.id
    ))


class TraceabilitySnippetHistoryModel(Base):
    __tablename__ = "traceability_snippets_history"
    __table_args__ = (UniqueConstraint("id", "version", name="uq_traceability_snippet_revision"),)
    extend_existing = True

    row_id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    id: Mapped[int] = mapped_column(Integer(), nullable=False, index=True)
    api_id: Mapped[int] = mapped_column(Integer(), nullable=False)
    root_id: Mapped[int] = mapped_column(
        ForeignKey("traceability_roots.id", ondelete="CASCADE"), nullable=False)
    section: Mapped[str] = mapped_column(String(), nullable=False)
    offset: Mapped[int] = mapped_column(Integer(), nullable=False)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    edited_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    version: Mapped[int] = mapped_column(Integer(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

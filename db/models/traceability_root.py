from datetime import datetime

from db.models.db_base import Base
from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from typing import Optional


_WORK_ITEMS = {
    "api": ("db.models.api", "ApiModel", "ApiHistoryModel"),
    "document": ("db.models.document", "DocumentModel", "DocumentHistoryModel"),
    "justification": ("db.models.justification", "JustificationModel", "JustificationHistoryModel"),
    "sw_requirement": ("db.models.sw_requirement", "SwRequirementModel", "SwRequirementHistoryModel"),
    "test_specification": ("db.models.test_specification", "TestSpecificationModel", "TestSpecificationHistoryModel"),
    "test_case": ("db.models.test_case", "TestCaseModel", "TestCaseHistoryModel"),
}


class TraceabilityRootModel(Base):
    """A work item selected as a root of one software component's traceability matrix.

    work_item_version=None means follow the latest revision. A positive integer pins
    the root to an immutable row in the corresponding work-item history table.
    """
    __tablename__ = "traceability_roots"
    __table_args__ = (
        UniqueConstraint("api_id", "work_item_type", "work_item_id", "work_item_version",
                         name="uq_traceability_root_work_item_revision"),
    )
    extend_existing = True

    id: Mapped[int] = mapped_column(Integer(), primary_key=True, autoincrement=True)
    api_id: Mapped[int] = mapped_column(ForeignKey("apis.id", ondelete="CASCADE"), nullable=False, index=True)
    work_item_type: Mapped[str] = mapped_column(String(30), nullable=False)
    work_item_id: Mapped[int] = mapped_column(Integer(), nullable=False)
    work_item_version: Mapped[Optional[int]] = mapped_column(Integer(), nullable=True)
    order_index: Mapped[int] = mapped_column(Integer(), nullable=False, default=0)

    @staticmethod
    def _models(work_item_type):
        import importlib
        work_item_type = str(work_item_type).replace("-", "_")
        spec = _WORK_ITEMS.get(work_item_type)
        if spec is None:
            raise ValueError("Unsupported work-item type")
        module = importlib.import_module(spec[0])
        return getattr(module, spec[1]), getattr(module, spec[2])

    def resolve_work_item(self, db_session):
        model, history_model = self._models(self.work_item_type)
        if self.work_item_version is None:
            item = db_session.query(model).filter(model.id == self.work_item_id).first()
            if item is None:
                return None
            return item.as_dict(full_data=True, db_session=db_session)

        revision = db_session.query(history_model).filter(
            history_model.id == self.work_item_id,
            history_model.version == self.work_item_version,
        ).first()
        if revision is None:
            return None
        result = {}
        for column in history_model.__table__.columns:
            value = getattr(revision, column.name)
            if isinstance(value, datetime):
                value = value.strftime(Base.dt_format_str)
            result[column.name] = value
        return result

    def as_dict(self, db_session):
        item = self.resolve_work_item(db_session)
        return {
            "id": self.id,
            "api_id": self.api_id,
            "work_item_type": self.work_item_type,
            "work_item_id": self.work_item_id,
            "work_item_version": self.work_item_version,
            "version_mode": "latest" if self.work_item_version is None else "pinned",
            "order_index": self.order_index,
            "work_item": item,
            "available": item is not None,
        }

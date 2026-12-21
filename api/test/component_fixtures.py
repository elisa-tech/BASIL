"""Explicit source-root setup for fixtures that exercise mapping behavior."""
from sqlalchemy import event
from sqlalchemy.orm import Session, object_session

from db.db_orm import DbInterface
from db.models.api import ApiModel
from db.models.document import DocumentModel
from db.models.traceability_root import TraceabilityRootModel


def make_component_fixture(api, library, library_version, source_url, category, checksum,
                           implementation_file, implementation_file_from_row, implementation_file_to_row,
                           tags, created_by):
    component = ApiModel(api, library, library_version, category, checksum, implementation_file,
                         implementation_file_from_row, implementation_file_to_row, tags, created_by)
    session = object_session(created_by)
    session.add(component)
    session.flush()
    if source_url:
        document = DocumentModel("Fixture source", "Source document for this mapping fixture.",
                                 "file", "", source_url, "", 0, 1, created_by)
        session.add(document)
        session.flush()
        root = TraceabilityRootModel(api_id=component.id, work_item_type="document",
                                     work_item_id=document.id, work_item_version=None, order_index=0)
        session.add(root)
        session.flush()
        component._fixture_root_id = root.id
    return component


@event.listens_for(Session, "before_flush")
def assign_fixture_mapping_roots(session, flush_context, instances):
    # This fixture setup never changes HTTP request payloads or server responses.
    # Native root tests pass explicit root IDs and do not use this factory.
    for item in list(session.new):
        if getattr(item, "__tablename__", "").endswith("_mapping_root") and hasattr(item, "root_id"):
            component = getattr(item, "api", None)
            if item.root_id is None and component is not None:
                item.root_id = getattr(component, "_fixture_root_id", None)


def root_id_for_component(component_id):
    if isinstance(component_id, bool) or not str(component_id).isdigit() or int(component_id) < 1:
        return None
    dbi = DbInterface("test")
    try:
        root = dbi.session.query(TraceabilityRootModel).filter_by(api_id=component_id).order_by(
            TraceabilityRootModel.order_index, TraceabilityRootModel.id).first()
        return root.id if root else None
    finally:
        dbi.close()

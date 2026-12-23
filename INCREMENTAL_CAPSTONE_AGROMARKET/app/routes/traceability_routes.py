"""Traceability REST routes delegating to shared TraceabilityDAO and HarvestBatchDAO."""

from fastapi import APIRouter, Depends

from app.dependencies import get_batch_dao, get_trace_dao
from app.models.traceability import TraceabilityCreate, TraceabilityUpdate
from dao import HarvestBatchDAO, TraceabilityDAO
from entity.traceability import TraceabilityEvent
from exception.domain_exceptions import NotFoundException

router = APIRouter(prefix="/traceability", tags=["Traceability"])


@router.post("/add")
def add_traceability_event(
    event: TraceabilityCreate,
    dao: TraceabilityDAO = Depends(get_trace_dao),
    batch_dao: HarvestBatchDAO = Depends(get_batch_dao),
):
    if batch_dao.get_by_id(event.batch_id) is None:
        raise NotFoundException("Harvest batch not found")
    created = dao.create(
        TraceabilityEvent(
            batch_id=event.batch_id,
            event_type=event.event_type,
            event_description=event.event_description,
            event_timestamp=event.event_timestamp,
            location=event.location,
        )
    )
    return {
        "message": "Traceability event added successfully",
        "trace_id": created.trace_id,
        "batch_id": created.batch_id,
        "event_type": created.event_type,
    }


@router.get("/")
def get_all_traceability_events(dao: TraceabilityDAO = Depends(get_trace_dao)):
    events = [e.to_dict() for e in dao.get_all()]
    return {"total_events": len(events), "events": events}


@router.get("/{trace_id}")
def get_traceability_by_id(trace_id: int, dao: TraceabilityDAO = Depends(get_trace_dao)):
    ev = dao.get_by_id(trace_id)
    if ev is None:
        raise NotFoundException("Traceability event not found")
    return ev.to_dict()


@router.put("/{trace_id}")
def update_traceability_event(
    trace_id: int, event: TraceabilityUpdate, dao: TraceabilityDAO = Depends(get_trace_dao)
):
    with dao._db_manager.transaction() as (_, cur):
        cur.execute(
            """
            UPDATE dbo.Traceability
            SET event_type = ?, event_description = ?, event_timestamp = ?, location = ?
            WHERE trace_id = ?
            """,
            (event.event_type, event.event_description, event.event_timestamp, event.location, trace_id),
        )
        if cur.rowcount == 0:
            raise NotFoundException("Traceability event not found")
    return {"message": "Traceability event updated successfully", "trace_id": trace_id}


@router.delete("/{trace_id}")
def delete_traceability_event(trace_id: int, dao: TraceabilityDAO = Depends(get_trace_dao)):
    if not dao.delete(trace_id):
        raise NotFoundException("Traceability event not found")
    return {"message": "Traceability event deleted successfully", "trace_id": trace_id}

import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models import RestrictedZone, ZoneEvent
from app.schemas import RestrictedZoneCreate, RestrictedZoneResponse, ZoneEventResponse

router = APIRouter(prefix="/api/zones", tags=["Restricted & Danger Zones"])


@router.get("", response_model=List[RestrictedZoneResponse])
def get_all_zones(db: Session = Depends(get_db)):
    """Retrieves all configured danger zones."""
    zones = db.query(RestrictedZone).all()
    results = []
    for z in zones:
        results.append(RestrictedZoneResponse(
            id=z.id,
            name=z.name,
            zone_type=z.zone_type,
            severity=getattr(z, "severity", "HIGH") or "HIGH",
            coordinates=json.loads(z.coordinates),
            color=z.color,
            cooldown_seconds=getattr(z, "cooldown_seconds", 12) or 12,
            is_active=z.is_active,
            created_at=z.created_at
        ))
    return results


@router.post("", response_model=RestrictedZoneResponse)
def create_zone(zone_data: RestrictedZoneCreate, db: Session = Depends(get_db)):
    """Creates a new polygon danger zone."""
    if len(zone_data.coordinates) < 3:
        raise HTTPException(status_code=400, detail="A polygon zone requires at least 3 points.")

    new_zone = RestrictedZone(
        name=zone_data.name,
        zone_type=zone_data.zone_type,
        severity=zone_data.severity.upper(),
        coordinates=json.dumps(zone_data.coordinates),
        color=zone_data.color,
        cooldown_seconds=zone_data.cooldown_seconds,
        is_active=zone_data.is_active
    )
    db.add(new_zone)
    db.commit()
    db.refresh(new_zone)

    return RestrictedZoneResponse(
        id=new_zone.id,
        name=new_zone.name,
        zone_type=new_zone.zone_type,
        severity=new_zone.severity,
        coordinates=json.loads(new_zone.coordinates),
        color=new_zone.color,
        cooldown_seconds=new_zone.cooldown_seconds,
        is_active=new_zone.is_active,
        created_at=new_zone.created_at
    )


@router.put("/{zone_id}", response_model=RestrictedZoneResponse)
def update_zone(zone_id: int, zone_data: RestrictedZoneCreate, db: Session = Depends(get_db)):
    """Updates an existing danger zone."""
    zone = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    zone.name = zone_data.name
    zone.zone_type = zone_data.zone_type
    zone.severity = zone_data.severity.upper()
    zone.coordinates = json.dumps(zone_data.coordinates)
    zone.color = zone_data.color
    zone.cooldown_seconds = zone_data.cooldown_seconds
    zone.is_active = zone_data.is_active

    db.commit()
    db.refresh(zone)

    return RestrictedZoneResponse(
        id=zone.id,
        name=zone.name,
        zone_type=zone.zone_type,
        severity=zone.severity,
        coordinates=json.loads(zone.coordinates),
        color=zone.color,
        cooldown_seconds=zone.cooldown_seconds,
        is_active=zone.is_active,
        created_at=zone.created_at
    )


@router.delete("/{zone_id}")
def delete_zone(zone_id: int, db: Session = Depends(get_db)):
    """Deletes a danger zone."""
    zone = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    db.delete(zone)
    db.commit()
    return {"message": f"Zone {zone_id} deleted successfully"}


@router.get("/events", response_model=List[ZoneEventResponse])
def get_zone_events(
    event_type: Optional[str] = Query(None),
    zone_type: Optional[str] = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db)
):
    """Retrieves chronological danger-zone intrusion and exit events."""
    query = db.query(ZoneEvent)

    if event_type:
        query = query.filter(ZoneEvent.event_type == event_type.upper())
    if zone_type:
        query = query.filter(ZoneEvent.zone_type == zone_type.lower())

    events = query.order_by(desc(ZoneEvent.timestamp)).limit(limit).all()
    return [ZoneEventResponse.from_orm(e) for e in events]

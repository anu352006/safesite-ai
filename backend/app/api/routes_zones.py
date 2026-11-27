import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import RestrictedZone
from app.schemas import RestrictedZoneCreate, RestrictedZoneResponse

router = APIRouter(prefix="/api/zones", tags=["Restricted Zones"])

@router.get("", response_model=List[RestrictedZoneResponse])
def get_all_zones(db: Session = Depends(get_db)):
    zones = db.query(RestrictedZone).all()
    results = []
    for z in zones:
        results.append(RestrictedZoneResponse(
            id=z.id,
            name=z.name,
            zone_type=z.zone_type,
            coordinates=json.loads(z.coordinates),
            color=z.color,
            is_active=z.is_active,
            created_at=z.created_at
        ))
    return results

@router.post("", response_model=RestrictedZoneResponse)
def create_zone(zone_data: RestrictedZoneCreate, db: Session = Depends(get_db)):
    if len(zone_data.coordinates) < 3:
        raise HTTPException(status_code=400, detail="A polygon zone requires at least 3 points.")
    
    new_zone = RestrictedZone(
        name=zone_data.name,
        zone_type=zone_data.zone_type,
        coordinates=json.dumps(zone_data.coordinates),
        color=zone_data.color,
        is_active=zone_data.is_active
    )
    db.add(new_zone)
    db.commit()
    db.refresh(new_zone)

    return RestrictedZoneResponse(
        id=new_zone.id,
        name=new_zone.name,
        zone_type=new_zone.zone_type,
        coordinates=json.loads(new_zone.coordinates),
        color=new_zone.color,
        is_active=new_zone.is_active,
        created_at=new_zone.created_at
    )

@router.put("/{zone_id}", response_model=RestrictedZoneResponse)
def update_zone(zone_id: int, zone_data: RestrictedZoneCreate, db: Session = Depends(get_db)):
    zone = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    zone.name = zone_data.name
    zone.zone_type = zone_data.zone_type
    zone.coordinates = json.dumps(zone_data.coordinates)
    zone.color = zone_data.color
    zone.is_active = zone_data.is_active

    db.commit()
    db.refresh(zone)

    return RestrictedZoneResponse(
        id=zone.id,
        name=zone.name,
        zone_type=zone.zone_type,
        coordinates=json.loads(zone.coordinates),
        color=zone.color,
        is_active=zone.is_active,
        created_at=zone.created_at
    )

@router.delete("/{zone_id}")
def delete_zone(zone_id: int, db: Session = Depends(get_db)):
    zone = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    db.delete(zone)
    db.commit()
    return {"message": f"Zone {zone_id} deleted successfully"}

@router.post("/seed")
def seed_default_zones(db: Session = Depends(get_db)):
    existing = db.query(RestrictedZone).count()
    if existing > 0:
        return {"message": "Zones already exist.", "count": existing}

    default_zones = [
        {
            "name": "Hazard Area Alpha",
            "zone_type": "danger",
            "coordinates": json.dumps([[0.55, 0.45], [0.95, 0.45], [0.95, 0.95], [0.55, 0.95]]),
            "color": "#EF4444",
            "is_active": True
        },
        {
            "name": "Heavy Machinery Perimeter",
            "zone_type": "warning",
            "coordinates": json.dumps([[0.10, 0.60], [0.45, 0.60], [0.45, 0.95], [0.10, 0.95]]),
            "color": "#F59E0B",
            "is_active": True
        }
    ]

    for z in default_zones:
        db.add(RestrictedZone(**z))
    db.commit()
    return {"message": "Default safety zones seeded successfully."}

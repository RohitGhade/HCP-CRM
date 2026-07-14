from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import HCP
from app.agent.tools import hcp_360_lookup

router = APIRouter(prefix="/api/hcp", tags=["hcp"])


@router.get("/search")
def search_hcp(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    matches = db.query(HCP).filter(HCP.name.ilike(f"%{q}%")).limit(10).all()
    return [
        {"id": m.id, "name": m.name, "specialty": m.specialty, "institution": m.institution}
        for m in matches
    ]


@router.get("/{hcp_id}/history")
def hcp_history(hcp_id: str, db: Session = Depends(get_db)):
    return hcp_360_lookup.run(db, hcp_id=hcp_id)

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Material

router = APIRouter(prefix="/api/materials", tags=["materials"])


@router.get("")
def list_materials(db: Session = Depends(get_db)):
    materials = db.query(Material).filter(Material.mlr_approved == 1).all()
    return [{"id": m.id, "name": m.name} for m in materials]

from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Interaction, InteractionFieldAudit
from app.schemas import InteractionCreate, InteractionOut, InteractionDraft

router = APIRouter(prefix="/api/hcp/interactions", tags=["interactions"])


@router.post("", response_model=InteractionOut)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    draft = payload.draft
    interaction = Interaction(
        hcp_id=draft.hcp_id,
        interaction_type=draft.interaction_type or "Meeting",
        occurred_at=draft.occurred_at or datetime.utcnow(),
        attendees=draft.attendees,
        topics_discussed=draft.topics_discussed or "",
        materials_shared=draft.materials_shared,
        samples_distributed=draft.samples_distributed,
        sentiment=draft.sentiment,
        outcomes=draft.outcomes or "",
        follow_up_actions=[f.model_dump() for f in draft.follow_up_actions],
        status=draft.status or "submitted",
        created_via=payload.created_via,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    for field_name, source in (draft.field_sources or {}).items():
        db.add(
            InteractionFieldAudit(
                interaction_id=interaction.id,
                field_name=field_name,
                old_value=None,
                new_value=str(getattr(draft, field_name, "")),
                source=source,
            )
        )
    db.commit()

    return interaction


@router.patch("/{interaction_id}", response_model=InteractionOut)
def edit_interaction(interaction_id: str, patch: dict, db: Session = Depends(get_db)):
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    for field_name, new_value in patch.items():
        if hasattr(interaction, field_name):
            old_value = getattr(interaction, field_name)
            setattr(interaction, field_name, new_value)
            db.add(
                InteractionFieldAudit(
                    interaction_id=interaction.id,
                    field_name=field_name,
                    old_value=str(old_value),
                    new_value=str(new_value),
                    source="manual",
                )
            )
    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction

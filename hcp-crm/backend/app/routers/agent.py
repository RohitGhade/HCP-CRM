from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ChatMessageIn, ChatMessageOut, NextBestAction
from app.agent.graph import run_agent_turn

router = APIRouter(prefix="/api/agent", tags=["agent"])


@router.post("/chat", response_model=ChatMessageOut)
def chat(payload: ChatMessageIn, db: Session = Depends(get_db)):
    final_state = run_agent_turn(
        db=db,
        message=payload.message,
        draft=payload.draft.model_dump(),
        consent_voice_note=payload.consent_voice_note,
    )

    return ChatMessageOut(
        assistant_message=final_state.get("assistant_message", ""),
        patch=final_state.get("patch", {}),
        suggestions=[NextBestAction(**s) for s in final_state.get("suggestions", [])],
        compliance_flag=final_state.get("compliance_flag"),
        intent=final_state.get("intent"),
    )

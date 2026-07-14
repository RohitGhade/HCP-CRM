from datetime import datetime
from typing import List, Optional, Literal, Any, Dict

from pydantic import BaseModel


class FollowUpAction(BaseModel):
    description: str
    due_date: Optional[str] = None
    status: Literal["open", "done"] = "open"


class InteractionDraft(BaseModel):
    id: Optional[str] = None
    hcp_id: Optional[str] = None
    hcp_name: Optional[str] = None
    interaction_type: Optional[str] = "Meeting"
    occurred_at: Optional[datetime] = None
    attendees: List[str] = []
    topics_discussed: Optional[str] = ""
    materials_shared: List[str] = []
    samples_distributed: List[Dict[str, Any]] = []
    sentiment: Optional[Literal["Positive", "Neutral", "Negative"]] = None
    outcomes: Optional[str] = ""
    follow_up_actions: List[FollowUpAction] = []
    status: Optional[str] = "draft"
    field_sources: Dict[str, str] = {}  # field_name -> "ai" | "manual"


class InteractionCreate(BaseModel):
    draft: InteractionDraft
    created_via: Literal["form", "chat"] = "form"


class InteractionOut(BaseModel):
    id: str
    hcp_id: Optional[str]
    interaction_type: str
    occurred_at: datetime
    attendees: List[str]
    topics_discussed: str
    materials_shared: List[str]
    samples_distributed: List[Dict[str, Any]]
    sentiment: Optional[str]
    outcomes: str
    follow_up_actions: List[Dict[str, Any]]
    status: str
    created_via: str

    class Config:
        from_attributes = True


class ChatMessageIn(BaseModel):
    message: str
    draft: InteractionDraft
    consent_voice_note: bool = False


class NextBestAction(BaseModel):
    action: str
    rationale: str
    priority: Literal["high", "medium", "low"] = "medium"


class ChatMessageOut(BaseModel):
    assistant_message: str
    patch: Dict[str, Any] = {}
    suggestions: List[NextBestAction] = []
    compliance_flag: Optional[str] = None
    intent: Optional[str] = None

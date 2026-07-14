from typing import Any, Dict, List, Optional, TypedDict


class AgentState(TypedDict, total=False):
    # Input
    message: str
    draft: Dict[str, Any]  # current InteractionDraft as dict
    consent_voice_note: bool

    # Routing
    intent: str  # "log_new" | "edit_existing" | "query_history" | "request_nba"

    # Working data threaded across nodes
    extracted_fields: Dict[str, Any]
    patch: Dict[str, Any]
    hcp_id: Optional[str]
    hcp_match_candidates: List[Dict[str, Any]]
    history: List[Dict[str, Any]]
    suggestions: List[Dict[str, Any]]
    compliance_flag: Optional[str]

    # Output
    assistant_message: str

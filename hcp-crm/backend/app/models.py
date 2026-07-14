import uuid
from datetime import datetime

from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Float, Integer, JSON
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class HCP(Base):
    __tablename__ = "hcp"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False, index=True)
    specialty = Column(String(255))
    institution = Column(String(255))

    interactions = relationship("Interaction", back_populates="hcp")


class Interaction(Base):
    __tablename__ = "interaction"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcp.id"))
    rep_id = Column(String(36))
    interaction_type = Column(String(50), default="Meeting")
    occurred_at = Column(DateTime, default=datetime.utcnow)
    attendees = Column(JSON, default=list)
    topics_discussed = Column(Text, default="")
    materials_shared = Column(JSON, default=list)
    samples_distributed = Column(JSON, default=list)
    sentiment = Column(String(20))
    outcomes = Column(Text, default="")
    follow_up_actions = Column(JSON, default=list)
    status = Column(String(20), default="draft")  # draft | submitted | pending_review
    created_via = Column(String(10), default="chat")  # form | chat
    created_at = Column(DateTime, default=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
    audit_entries = relationship("InteractionFieldAudit", back_populates="interaction")


class InteractionFieldAudit(Base):
    __tablename__ = "interaction_field_audit"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    interaction_id = Column(String(36), ForeignKey("interaction.id"))
    field_name = Column(String(100))
    old_value = Column(Text)
    new_value = Column(Text)
    source = Column(String(10))  # ai | manual
    confidence = Column(Float, nullable=True)
    changed_at = Column(DateTime, default=datetime.utcnow)

    interaction = relationship("Interaction", back_populates="audit_entries")


class Material(Base):
    __tablename__ = "material"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    mlr_approved = Column(Integer, default=1)  # boolean-ish for sqlite/pg portability

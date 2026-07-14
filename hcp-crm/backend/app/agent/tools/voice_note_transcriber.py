"""
Tool 6 (bonus) — voice_note_transcriber

Gated behind explicit consent (matches the "Summarize from Voice Note
(Requires Consent)" link in the UI). Transcribes audio and re-enters the
graph at the IntentClassifier node as if the transcript were typed text.

NOTE: Groq also hosts Whisper-family speech models; swap
`transcribe_audio` to call `client.audio.transcriptions.create(...)`
against a Groq whisper model when wiring this up for real.
"""
from typing import Optional


class ConsentRequiredError(Exception):
    pass


def run(audio_bytes: bytes, consent: bool) -> str:
    if not consent:
        raise ConsentRequiredError(
            "Voice note summarization requires explicit rep consent before transcription."
        )
    # Placeholder — wire to Groq's whisper-large-v3 endpoint:
    # client.audio.transcriptions.create(file=..., model="whisper-large-v3")
    raise NotImplementedError("Wire this up to Groq's audio transcription endpoint.")

"""
Session Memory Module
Manages conversation history and context window for each session
"""
import time
import uuid
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from collections import OrderedDict

from app.config import MAX_HISTORY_LENGTH, SESSION_EXPIRY_MINUTES


@dataclass
class Message:
    """Single chat message"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
        }


@dataclass
class Session:
    """Chat session with history"""
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    messages: List[Message] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    last_active: float = field(default_factory=time.time)
    title: str = "New Chat"

    def add_message(self, role: str, content: str) -> None:
        """Add a message to the session"""
        self.messages.append(Message(role=role, content=content))
        self.last_active = time.time()

        # Trim to max history length
        if len(self.messages) > MAX_HISTORY_LENGTH * 2:
            self.messages = self.messages[-(MAX_HISTORY_LENGTH * 2):]

    def get_messages(self) -> List[Dict[str, str]]:
        """Get recent conversation turns as chat messages for the model"""
        return [
            {"role": msg.role, "content": msg.content}
            for msg in self.messages[-MAX_HISTORY_LENGTH:]
        ]

    def get_history(self, max_tokens: int = 1000) -> str:
        """Get formatted conversation history"""
        history = ""
        for msg in self.messages[-MAX_HISTORY_LENGTH:]:
            prefix = "User: " if msg.role == "user" else "Assistant: "
            history += f"{prefix}{msg.content}\n"
        return history

    def is_expired(self, expiry_minutes: int = SESSION_EXPIRY_MINUTES) -> bool:
        """Check if session has expired"""
        return (time.time() - self.last_active) > (expiry_minutes * 60)

    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "title": self.title,
            "created_at": self.created_at,
            "last_active": self.last_active,
            "message_count": len(self.messages),
            "messages": [m.to_dict() for m in self.messages],
        }


class SessionManager:
    """
    Manages multiple chat sessions with automatic expiry
    """

    def __init__(self):
        self._sessions: Dict[str, Session] = OrderedDict()
        self._cleanup_interval = 300  # 5 minutes
        self._last_cleanup = time.time()

    def create_session(self) -> Session:
        """Create a new chat session"""
        session = Session()
        self._sessions[session.session_id] = session
        self._cleanup_expired()
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID, or None if not found"""
        session = self._sessions.get(session_id)
        if session and session.is_expired():
            self.delete_session(session_id)
            return None
        if session:
            session.last_active = time.time()
        return session

    def get_or_create_session(self, session_id: Optional[str] = None) -> Session:
        """Get existing session or create new one"""
        if session_id and session_id in self._sessions:
            session = self._sessions[session_id]
            if not session.is_expired():
                session.last_active = time.time()
                return session
            else:
                self.delete_session(session_id)

        return self.create_session()

    def delete_session(self, session_id: str) -> None:
        """Delete a session"""
        self._sessions.pop(session_id, None)

    def list_sessions(self) -> List[Dict]:
        """List all active sessions"""
        self._cleanup_expired()
        return [
            {
                "session_id": s.session_id,
                "title": s.title,
                "last_active": s.last_active,
                "message_count": len(s.messages),
            }
            for s in self._sessions.values()
        ]

    def rename_session(self, session_id: str, title: str) -> bool:
        """Rename a session"""
        session = self._sessions.get(session_id)
        if session:
            session.title = title
            return True
        return False

    def _cleanup_expired(self) -> None:
        """Remove expired sessions"""
        now = time.time()
        if now - self._last_cleanup < self._cleanup_interval:
            return

        expired_ids = [
            sid for sid, session in self._sessions.items()
            if session.is_expired()
        ]
        for sid in expired_ids:
            del self._sessions[sid]

        self._last_cleanup = now


# Global session manager instance
session_manager = SessionManager()

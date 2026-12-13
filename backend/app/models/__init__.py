"""ORM models export for metadata discovery."""

from app.models.appointment import Appointment
from app.models.conversation import Conversation
from app.models.lead import Lead
from app.models.message import Message
from app.models.property import Property

__all__ = ["Property", "Lead", "Conversation", "Message", "Appointment"]

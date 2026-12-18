from pydantic import ValidationError

from app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate
)

# Valid title
conversation = ConversationCreate(title=" Python Learning ")

print(conversation.title)

# Invalid title
try:
    ConversationUpdate(title="   ")
except ValidationError:
    print("Whitespace-only title rejected successfully.")
from app.core.jwt import (
    create_access_token,
    verify_access_token
)

# Generate token
token = create_access_token("test-user-123")

print("TOKEN GENERATED")

# Verify valid token
user_id = verify_access_token(token)

print("Valid token user ID:", user_id)

# Verify invalid token
invalid_user = verify_access_token("invalid-token")

print("Invalid token result:", invalid_user)
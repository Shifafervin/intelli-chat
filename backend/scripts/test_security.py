from app.core.security import hash_password, verify_password


def test_password_hashing():

    password = "MySecurePassword123"

    # Generate password hash
    hashed_password = hash_password(password)

    print("Original password:", password)
    print("Hashed password:", hashed_password)

    # Verify correct password
    result = verify_password(password, hashed_password)
    print("Correct password verification:", result)

    # Verify incorrect password
    result = verify_password("WrongPassword123", hashed_password)
    print("Wrong password verification:", result)


if __name__ == "__main__":
    test_password_hashing()
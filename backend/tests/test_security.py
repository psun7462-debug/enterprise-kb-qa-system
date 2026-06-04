from app.core.security import hash_password, verify_password


def test_hash_and_verify_password():
    password_hash = hash_password("demo123456")
    assert verify_password("demo123456", password_hash)
    assert not verify_password("wrong-password", password_hash)


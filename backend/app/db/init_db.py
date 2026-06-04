from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User

DEMO_PASSWORD_HASH = "pbkdf2_sha256$260000$demo_salt_2026$e2a3191be61ff831d2517f71b925ccca086c763d2e5f8d81d37bd775180d0cef"


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        demo_user = db.query(User).filter(User.username == "demo").first()
        if not demo_user:
            db.add(User(username="demo", nickname="演示用户", password_hash=DEMO_PASSWORD_HASH))
            db.commit()


if __name__ == "__main__":
    init_db()

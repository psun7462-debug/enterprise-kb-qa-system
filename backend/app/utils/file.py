from pathlib import Path
import shutil
import uuid

from fastapi import UploadFile

from app.core.config import settings


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")


def safe_upload_path(user_id: int, knowledge_base_id: int, filename: str) -> Path:
    extension = get_file_extension(filename)
    stored_name = f"{uuid.uuid4().hex}.{extension}" if extension else uuid.uuid4().hex
    directory = settings.upload_path / str(user_id) / str(knowledge_base_id)
    directory.mkdir(parents=True, exist_ok=True)
    return directory / stored_name


def save_upload_file(upload_file: UploadFile, destination: Path) -> None:
    with destination.open("wb") as buffer:
        shutil.copyfileobj(upload_file.file, buffer)


def remove_file_if_exists(path: str | Path) -> None:
    file_path = Path(path)
    if file_path.exists() and file_path.is_file():
        file_path.unlink()


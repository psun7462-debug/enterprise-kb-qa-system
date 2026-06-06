from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip(".")


def safe_upload_path(user_id: int, knowledge_base_id: int, filename: str) -> Path:
    extension = get_file_extension(filename)
    stored_name = f"{uuid.uuid4().hex}.{extension}" if extension else uuid.uuid4().hex
    directory = settings.upload_path / str(user_id) / str(knowledge_base_id)
    directory.mkdir(parents=True, exist_ok=True)
    return directory / stored_name


def save_upload_file(upload_file: UploadFile, destination: Path, max_size_bytes: int | None = None) -> None:
    max_size_bytes = max_size_bytes or settings.max_upload_size_mb * 1024 * 1024
    written = 0
    with destination.open("wb") as buffer:
        while chunk := upload_file.file.read(1024 * 1024):
            written += len(chunk)
            if written > max_size_bytes:
                buffer.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"文件大小不能超过 {settings.max_upload_size_mb}MB",
                )
            buffer.write(chunk)


def remove_file_if_exists(path: str | Path) -> None:
    file_path = Path(path)
    if file_path.exists() and file_path.is_file():
        file_path.unlink()

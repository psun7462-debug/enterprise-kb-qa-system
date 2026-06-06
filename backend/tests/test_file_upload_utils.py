from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile

from app.services.document_service import SUPPORTED_FILE_TYPES
from app.utils.file import save_upload_file


def test_supported_file_types_include_common_text_formats():
    assert {"txt", "md", "markdown", "csv", "tsv", "json", "log"}.issubset(SUPPORTED_FILE_TYPES)


def test_save_upload_file_rejects_files_over_limit(tmp_path):
    upload = UploadFile(filename="large.txt", file=BytesIO(b"abcdef"))
    destination = tmp_path / "large.txt"

    with pytest.raises(HTTPException) as exc_info:
        save_upload_file(upload, destination, max_size_bytes=5)

    assert exc_info.value.status_code == 413
    assert not destination.exists()


def test_save_upload_file_persists_file_within_limit(tmp_path):
    upload = UploadFile(filename="small.txt", file=BytesIO(b"abcde"))
    destination = tmp_path / "small.txt"

    save_upload_file(upload, destination, max_size_bytes=5)

    assert destination.read_bytes() == b"abcde"

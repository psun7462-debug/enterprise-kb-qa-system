from app.schemas.chat import RetrievedChunk
from app.services.rag_service import build_user_prompt


def test_prompt_contains_context_and_question():
    chunk = RetrievedChunk(
        vector_id="doc-1-chunk-0",
        document_id=1,
        document_name="demo.txt",
        chunk_index=0,
        content="MVP 支持上传 TXT 文档。",
        score=0.91,
    )
    prompt = build_user_prompt("MVP 支持什么文档？", [chunk])
    assert "demo.txt" in prompt
    assert "MVP 支持上传 TXT 文档" in prompt
    assert "MVP 支持什么文档" in prompt


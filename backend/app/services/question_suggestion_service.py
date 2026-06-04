import json
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.redis import get_redis_client
from app.models.document import Document, DocumentChunk
from app.schemas.knowledge_base import SuggestedQuestion
from app.services.llm_service import llm_service


@dataclass(frozen=True)
class SuggestionSource:
    document_name: str
    content: str


SUGGESTION_SYSTEM_PROMPT = """你是企业知识库导读助手。
你的任务是根据给定资料，生成用户最值得提问的问题。
只能基于资料内容生成问题，不要编造资料外的信息。
输出必须是 JSON 字符串数组，不要输出解释文字。"""


def suggest_questions_for_knowledge_base(
    db: Session,
    user_id: int,
    knowledge_base_id: int,
    limit: int = 6,
) -> list[SuggestedQuestion]:
    cached = _load_cached_suggestions(user_id, knowledge_base_id, limit)
    if cached is not None:
        return cached

    sources = _load_suggestion_sources(db, user_id, knowledge_base_id)
    if not sources:
        return []

    try:
        llm_questions = _generate_with_llm(sources, limit)
    except Exception:
        llm_questions = []

    if llm_questions:
        suggestions = _attach_sources(llm_questions, sources, limit)
    else:
        suggestions = build_fallback_suggestions(sources, limit)
    _store_cached_suggestions(user_id, knowledge_base_id, limit, suggestions)
    return suggestions


def build_fallback_suggestions(sources: list[SuggestionSource], limit: int = 6) -> list[SuggestedQuestion]:
    generic_questions = [
        "这个知识库主要讲了哪些内容？",
        "这份资料里有哪些关键规则或要求？",
        "资料中提到的核心流程是什么？",
    ]
    suggestions: list[SuggestedQuestion] = []
    seen: set[str] = set()

    for source in sources[:3]:
        question = f"{source.document_name} 的核心内容是什么？"
        if question not in seen:
            suggestions.append(_suggestion(question, source))
            seen.add(question)

    for source in sources:
        sentence = _first_sentence(source.content)
        if not sentence:
            continue
        topic = _shorten(sentence, 28)
        question = f"资料中关于“{topic}”是怎么说明的？"
        if question not in seen:
            suggestions.append(_suggestion(question, source))
            seen.add(question)
        if len(suggestions) >= limit:
            return suggestions

    for question in generic_questions:
        if question not in seen:
            suggestions.append(_suggestion(question, sources[0]))
            seen.add(question)
        if len(suggestions) >= limit:
            break
    return suggestions[:limit]


def _load_suggestion_sources(db: Session, user_id: int, knowledge_base_id: int) -> list[SuggestionSource]:
    stmt = (
        select(Document.filename, DocumentChunk.content)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(
            DocumentChunk.user_id == user_id,
            DocumentChunk.knowledge_base_id == knowledge_base_id,
            Document.status == "success",
        )
        .order_by(Document.created_at.desc(), DocumentChunk.chunk_index.asc())
        .limit(12)
    )
    rows = db.execute(stmt).all()
    return [
        SuggestionSource(document_name=row.filename, content=_normalize_content(row.content))
        for row in rows
        if _normalize_content(row.content)
    ]


def _generate_with_llm(sources: list[SuggestionSource], limit: int) -> list[str]:
    context = "\n\n".join(
        f"[文档：{source.document_name}]\n{_shorten(source.content, 900)}"
        for source in sources[:8]
    )
    user_prompt = f"""请根据下面的知识库资料，生成 {limit} 个用户最值得问的问题。
问题要具体、自然，适合直接放进企业知识库问答框。
不要问资料中没有依据的问题。

知识库资料：
{context}"""
    raw = llm_service.chat(
        [
            {"role": "system", "content": SUGGESTION_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]
    )
    return _parse_questions(raw, limit)


def _parse_questions(raw: str, limit: int) -> list[str]:
    text = raw.strip()
    match = re.search(r"\[[\s\S]*\]", text)
    if match:
        text = match.group(0)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = []
    if not isinstance(parsed, list):
        return []

    questions: list[str] = []
    seen: set[str] = set()
    for item in parsed:
        question = str(item).strip().strip("。")
        if not question:
            continue
        if not question.endswith(("？", "?")):
            question = f"{question}？"
        if question not in seen:
            questions.append(question)
            seen.add(question)
        if len(questions) >= limit:
            break
    return questions


def _attach_sources(questions: list[str], sources: list[SuggestionSource], limit: int) -> list[SuggestedQuestion]:
    suggestions: list[SuggestedQuestion] = []
    for index, question in enumerate(questions[:limit]):
        source = sources[index % len(sources)]
        suggestions.append(_suggestion(question, source))
    return suggestions


def _suggestion(question: str, source: SuggestionSource) -> SuggestedQuestion:
    return SuggestedQuestion(
        question=question,
        source_document=source.document_name,
        source_preview=_shorten(_first_sentence(source.content) or source.content, 90),
    )


def _normalize_content(content: str) -> str:
    return re.sub(r"\s+", " ", content).strip()


def _first_sentence(content: str) -> str:
    parts = re.split(r"[。！？!?；;\n]", content.strip())
    return next((part.strip() for part in parts if part.strip()), "")


def _shorten(text: str, max_length: int) -> str:
    normalized = _normalize_content(text)
    if len(normalized) <= max_length:
        return normalized
    return f"{normalized[:max_length].rstrip()}..."


def _suggestion_cache_key(user_id: int, knowledge_base_id: int, limit: int) -> str:
    return f"suggestions:{user_id}:{knowledge_base_id}:{limit}"


def _load_cached_suggestions(user_id: int, knowledge_base_id: int, limit: int) -> list[SuggestedQuestion] | None:
    if settings.suggestion_cache_ttl_seconds <= 0:
        return None
    client = get_redis_client()
    if not client:
        return None
    try:
        raw = client.get(_suggestion_cache_key(user_id, knowledge_base_id, limit))
    except Exception:
        return None
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, list):
        return None
    return [SuggestedQuestion.model_validate(item) for item in data]


def _store_cached_suggestions(user_id: int, knowledge_base_id: int, limit: int, suggestions: list[SuggestedQuestion]) -> None:
    if settings.suggestion_cache_ttl_seconds <= 0:
        return
    client = get_redis_client()
    if not client:
        return
    try:
        client.setex(
            _suggestion_cache_key(user_id, knowledge_base_id, limit),
            settings.suggestion_cache_ttl_seconds,
            json.dumps([suggestion.model_dump() for suggestion in suggestions], ensure_ascii=False),
        )
    except Exception:
        pass

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SemanticChunk:
    chunk_index: int
    parent_index: int
    child_index: int
    section_title: str
    child_content: str
    parent_content: str


@dataclass(frozen=True)
class _Section:
    title: str
    paragraphs: list[str]


def split_text_semantically(
    text: str,
    *,
    parent_size: int = 800,
    child_size: int = 220,
    overlap_ratio: float = 0.15,
) -> list[SemanticChunk]:
    normalized = _normalize_text(text)
    sections = _extract_sections(normalized)
    chunks: list[SemanticChunk] = []
    chunk_index = 0
    parent_index = 0

    for section in sections:
        parent_texts = _build_parent_chunks(section, max(300, parent_size), overlap_ratio)
        for parent_text in parent_texts:
            child_texts = _build_child_chunks(parent_text, section.title, max(80, child_size), overlap_ratio)
            for child_index, child_text in enumerate(child_texts):
                chunks.append(
                    SemanticChunk(
                        chunk_index=chunk_index,
                        parent_index=parent_index,
                        child_index=child_index,
                        section_title=section.title,
                        child_content=child_text,
                        parent_content=parent_text,
                    )
                )
                chunk_index += 1
            parent_index += 1

    return chunks


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def _extract_sections(text: str) -> list[_Section]:
    sections: list[_Section] = []
    current_title = "全文"
    current_paragraphs: list[str] = []
    paragraph_lines: list[str] = []

    def flush_paragraph() -> None:
        if paragraph_lines:
            current_paragraphs.append(" ".join(paragraph_lines).strip())
            paragraph_lines.clear()

    def flush_section() -> None:
        if current_paragraphs:
            sections.append(_Section(title=current_title, paragraphs=list(current_paragraphs)))
            current_paragraphs.clear()

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            flush_paragraph()
            continue
        if _looks_like_heading(line):
            flush_paragraph()
            flush_section()
            current_title = line
            continue
        paragraph_lines.append(line)

    flush_paragraph()
    flush_section()
    if not sections and text:
        sections.append(_Section(title="全文", paragraphs=[text]))
    return sections


def _looks_like_heading(line: str) -> bool:
    if len(line) > 48:
        return False
    if re.match(r"^第[一二三四五六七八九十百千万0-9]+[章节部分节]\s*", line):
        return True
    if re.match(r"^#{1,6}\s+\S+", line):
        return True
    if re.match(r"^[0-9]+(?:\.[0-9]+)*[、.．)]\s*\S+", line) and not re.search(r"[。！？!?；;]", line):
        return True
    if re.match(r"^[一二三四五六七八九十]+[、.．)]\s*\S+", line) and not re.search(r"[。！？!?；;]", line):
        return True
    return bool(len(line) <= 32 and not re.search(r"[。！？!?；;：:，,]", line))


def _build_parent_chunks(section: _Section, target_size: int, overlap_ratio: float) -> list[str]:
    units = _prepare_units(section.paragraphs, target_size)
    if not units:
        return []

    overlap_size = max(1, int(target_size * overlap_ratio))
    chunks: list[str] = []
    current: list[str] = []
    current_len = len(section.title) + 1

    for unit in units:
        unit_len = len(unit)
        if current and current_len + unit_len + 1 > target_size:
            chunks.append(_join_with_title(section.title, current))
            current = _tail_overlap_units(current, overlap_size, max_size=max(overlap_size, target_size // 3))
            current_len = len(section.title) + 1 + sum(len(item) + 1 for item in current)
        current.append(unit)
        current_len += unit_len + 1

    if current:
        chunks.append(_join_with_title(section.title, current))
    return _dedupe_preserve_order(chunks)


def _prepare_units(paragraphs: list[str], target_size: int) -> list[str]:
    units: list[str] = []
    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= target_size:
            units.append(paragraph)
            continue
        units.extend(_split_by_sentences(paragraph, max(120, target_size // 2)))
    return units


def _build_child_chunks(parent_text: str, section_title: str, target_size: int, overlap_ratio: float) -> list[str]:
    body = parent_text
    if parent_text.startswith(section_title):
        body = parent_text[len(section_title) :].strip()
    units = _split_by_sentences(body, target_size)
    if not units:
        return [parent_text]

    overlap_size = max(1, int(target_size * overlap_ratio))
    chunks: list[str] = []
    current: list[str] = []
    current_len = len(section_title) + 1

    for unit in units:
        unit_len = len(unit)
        if current and current_len + unit_len + 1 > target_size:
            chunks.append(_join_with_title(section_title, current))
            current = _tail_overlap_units(current, overlap_size, max_size=max(overlap_size, int(target_size * 0.4)))
            current_len = len(section_title) + 1 + sum(len(item) + 1 for item in current)
        current.append(unit)
        current_len += unit_len + 1

    if current:
        chunks.append(_join_with_title(section_title, current))
    return _dedupe_preserve_order(chunks)


def _split_by_sentences(text: str, target_size: int) -> list[str]:
    pieces = [item.strip() for item in re.split(r"(?<=[。！？!?；;])\s*", text) if item.strip()]
    if not pieces:
        pieces = [text.strip()]

    units: list[str] = []
    current = ""
    for piece in pieces:
        if len(piece) > target_size:
            if current:
                units.append(current)
                current = ""
            units.extend(_split_by_length(piece, target_size))
            continue
        if current and len(current) + len(piece) > target_size:
            units.append(current)
            current = piece
        else:
            current = f"{current}{piece}" if current else piece
    if current:
        units.append(current)
    return units


def _split_by_length(text: str, target_size: int) -> list[str]:
    overlap = max(1, int(target_size * 0.15))
    step = max(1, target_size - overlap)
    return [text[index : index + target_size].strip() for index in range(0, len(text), step) if text[index : index + target_size].strip()]


def _tail_overlap_units(units: list[str], overlap_size: int, max_size: int | None = None) -> list[str]:
    tail: list[str] = []
    tail_len = 0
    for unit in reversed(units):
        if max_size is not None and tail and tail_len + len(unit) > max_size:
            break
        if max_size is not None and not tail and len(unit) > max_size:
            return [unit[-overlap_size:]]
        tail.insert(0, unit)
        tail_len += len(unit)
        if tail_len >= overlap_size:
            break
    return tail


def _join_with_title(title: str, units: list[str]) -> str:
    body = "\n".join(item.strip() for item in units if item.strip()).strip()
    if not title or title == "全文":
        return body
    return f"{title}\n{body}".strip()


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    deduped: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        deduped.append(item)
    return deduped

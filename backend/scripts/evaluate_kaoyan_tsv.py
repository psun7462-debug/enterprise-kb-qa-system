from __future__ import annotations

import argparse
import csv
import difflib
import re
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import httpx


DEFAULT_CASES = Path(__file__).with_name("kaoyan_eval_cases_200.tsv")
DEFAULT_OUTPUT = Path.home() / "Desktop" / "考研正确率测试结果.csv"


def main() -> None:
    args = parse_args()
    cases = load_cases(args.cases)

    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=args.timeout) as client:
        token = login_or_register(client, args.username, args.password)
        client.headers.update({"Authorization": f"Bearer {token}"})

        knowledge_base_id = args.knowledge_base_id or create_knowledge_base(client)
        if args.knowledge_base_id is None or args.upload_document:
            upload_path = build_upload_document(cases)
            document_id = upload_document(client, knowledge_base_id, upload_path)
            wait_for_document(client, knowledge_base_id, document_id, args.poll_seconds)

        results: list[dict[str, Any]] = []
        selected_cases = cases[: args.limit] if args.limit else cases
        for index, case in enumerate(selected_cases, start=1):
            result = ask_case(client, knowledge_base_id, case, index)
            result.update(score_answer(result["answer"], case["standard_answer"], args.pass_score))
            results.append({**case, **result})
            print_case(index, len(selected_cases), results[-1])

    write_results(args.output, results)
    print_summary(results, args.output)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate kaoyan TSV cases through the local RAG HTTP API.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--username", default="demo")
    parser.add_argument("--password", default="demo123456")
    parser.add_argument("--knowledge-base-id", type=int, help="Use an existing knowledge base instead of creating one.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--upload-document", action="store_true", help="Upload the TSV to the selected knowledge base before testing.")
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--poll-seconds", type=int, default=120)
    parser.add_argument("--pass-score", type=float, default=0.35, help="Sequence similarity threshold for auto pass.")
    parser.add_argument("--limit", type=int, default=0, help="Only test the first N cases. 0 means all cases.")
    return parser.parse_args()


def load_cases(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Test file does not exist: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t")
        rows = [
            {
                "id": (row.get("编号") or "").strip(),
                "category": (row.get("类别") or "").strip(),
                "question": (row.get("问题") or "").strip(),
                "standard_answer": (row.get("标准答案") or "").strip(),
            }
            for row in reader
        ]
    cases = [row for row in rows if row["question"] and row["standard_answer"]]
    if not cases:
        raise ValueError(f"No valid cases found in: {path}")
    return cases


def build_upload_document(cases: list[dict[str, str]]) -> Path:
    temp_file = NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False)
    with temp_file:
        for case in cases:
            temp_file.write(f"编号：{case['id']}\n")
            temp_file.write(f"类别：{case['category']}\n")
            temp_file.write(f"问题：{case['question']}\n")
            temp_file.write(f"标准答案：{case['standard_answer']}\n\n")
    return Path(temp_file.name)


def login_or_register(client: httpx.Client, username: str, password: str) -> str:
    response = client.post("/auth/login", json={"username": username, "password": password})
    if response.status_code == 401:
        response = client.post("/auth/register", json={"username": username, "password": password, "nickname": username})
    response.raise_for_status()
    return str(response.json()["access_token"])


def create_knowledge_base(client: httpx.Client) -> int:
    response = client.post(
        "/knowledge-bases",
        json={"name": f"考研正确率测试 {time.strftime('%Y%m%d-%H%M%S')}", "description": "由 evaluate_kaoyan_tsv.py 自动创建"},
    )
    response.raise_for_status()
    return int(response.json()["id"])


def upload_document(client: httpx.Client, knowledge_base_id: int, document_path: Path) -> int:
    with document_path.open("rb") as file:
        response = client.post(
            f"/knowledge-bases/{knowledge_base_id}/documents",
            files={"file": (document_path.name, file, "text/plain")},
        )
    if response.status_code >= 400:
        raise RuntimeError(f"Upload failed: HTTP {response.status_code}, detail={response.text}")
    return int(response.json()["id"])


def wait_for_document(client: httpx.Client, knowledge_base_id: int, document_id: int, poll_seconds: int) -> None:
    deadline = time.perf_counter() + poll_seconds
    last_status = "processing"
    while time.perf_counter() < deadline:
        try:
            response = client.get(f"/knowledge-bases/{knowledge_base_id}/documents", params={"limit": 200, "offset": 0})
            response.raise_for_status()
        except httpx.RemoteProtocolError as exc:
            raise RuntimeError(
                "The backend disconnected while processing the uploaded document. "
                "Check the uvicorn terminal. If it mentions Chroma or hnsw, rebuild backend/chroma_data."
            ) from exc
        documents = response.json()
        document = next((item for item in documents if int(item["id"]) == document_id), None)
        if document:
            last_status = str(document["status"])
            if last_status == "success":
                return
            if last_status == "failed":
                raise RuntimeError(document.get("error_message") or "Document processing failed")
        time.sleep(1.5)
    raise TimeoutError(f"Timed out waiting for document processing. Last status: {last_status}")


def ask_case(client: httpx.Client, knowledge_base_id: int, case: dict[str, str], index: int) -> dict[str, Any]:
    response = client.post("/chat/sessions", json={"knowledge_base_id": knowledge_base_id, "title": f"考研评测 {index}"})
    response.raise_for_status()
    session_id = int(response.json()["id"])

    started = time.perf_counter()
    response = client.post(f"/chat/sessions/{session_id}/messages", json={"question": case["question"], "top_k": 5})
    response.raise_for_status()
    elapsed_ms = (time.perf_counter() - started) * 1000
    payload = response.json()
    metrics = payload.get("metrics") or {}
    return {
        "answer": str(payload.get("answer") or ""),
        "citation_count": len(payload.get("citations") or []),
        "total_ms": elapsed_ms,
        "backend_total_ms": metrics.get("total_ms", ""),
        "generation_ms": metrics.get("generation_ms", ""),
        "generation_mode": metrics.get("generation_mode", ""),
        "llm_used": metrics.get("llm_used", ""),
    }


def score_answer(answer: str, standard_answer: str, pass_score: float) -> dict[str, Any]:
    normalized_answer = normalize(answer)
    normalized_standard = normalize(standard_answer)
    similarity = difflib.SequenceMatcher(None, normalized_answer, normalized_standard).ratio()

    standard_terms = extract_terms(standard_answer)
    hit_terms = [term for term in standard_terms if normalize(term) in normalized_answer]
    keyword_recall = len(hit_terms) / len(standard_terms) if standard_terms else 0.0
    score = max(similarity, keyword_recall)
    return {
        "similarity": similarity,
        "keyword_recall": keyword_recall,
        "score": score,
        "passed": score >= pass_score,
        "hit_terms": "、".join(hit_terms),
    }


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text.lower())


def extract_terms(text: str) -> list[str]:
    terms = re.findall(r"[A-Za-z][A-Za-z0-9+-]*|[\u4e00-\u9fff]{2,}", text)
    seen: set[str] = set()
    result: list[str] = []
    for term in terms:
        if len(term) <= 1 or term in seen:
            continue
        seen.add(term)
        result.append(term)
    return result[:12]


def print_case(index: int, total: int, result: dict[str, Any]) -> None:
    mark = "PASS" if result["passed"] else "FAIL"
    print(
        f"[{index:03d}/{total:03d}] {mark} #{result['id']} {result['category']} "
        f"score={result['score']:.2f} sim={result['similarity']:.2f} kw={result['keyword_recall']:.2f} "
        f"mode={result.get('generation_mode', '')} llm={result.get('llm_used', '')} "
        f"citations={result['citation_count']} total={result['total_ms']:.0f}ms"
    )


def write_results(path: Path, results: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "id",
        "category",
        "question",
        "standard_answer",
        "answer",
        "passed",
        "score",
        "similarity",
        "keyword_recall",
        "hit_terms",
        "citation_count",
        "total_ms",
        "backend_total_ms",
        "generation_ms",
        "generation_mode",
        "llm_used",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for result in results:
            writer.writerow({field: result.get(field, "") for field in fields})


def print_summary(results: list[dict[str, Any]], output_path: Path) -> None:
    total = len(results)
    passed = sum(1 for item in results if item["passed"])
    llm_used = sum(1 for item in results if str(item.get("llm_used")).lower() == "true")
    average_score = sum(float(item["score"]) for item in results) / total if total else 0.0
    average_ms = sum(float(item["total_ms"]) for item in results) / total if total else 0.0
    print("\n总体结果")
    print(f"- 通过：{passed} / {total}，正确率：{passed / total:.1%}")
    print(f"- 平均得分：{average_score:.2f}")
    print(f"- 平均耗时：{average_ms:.0f}ms")
    print(f"- 调用大模型：{llm_used} / {total}")
    print(f"- 结果文件：{output_path}")

    print("\n分类结果")
    for category in sorted({item["category"] for item in results}):
        items = [item for item in results if item["category"] == category]
        category_passed = sum(1 for item in items if item["passed"])
        print(f"- {category}: {category_passed} / {len(items)}")


if __name__ == "__main__":
    main()

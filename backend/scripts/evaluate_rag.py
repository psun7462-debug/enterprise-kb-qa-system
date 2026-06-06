from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import time
from pathlib import Path
from typing import Any

import httpx


DEFAULT_CASES = Path(__file__).with_name("rag_eval_cases.json")
DEFAULT_DOCUMENT = Path.home() / "Desktop" / "企业知识库RAG超长测试文本.txt"
DEFAULT_FAILURES_CSV = Path.home() / "Desktop" / "rag_eval_failures.csv"
DEFAULT_RESULTS_CSV = Path.home() / "Desktop" / "rag_eval_results.csv"


def main() -> None:
    args = parse_args()
    cases = load_cases(args.cases)
    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=args.timeout) as client:
        token = login(client, args.username, args.password)
        client.headers.update({"Authorization": f"Bearer {token}"})
        knowledge_base_id = args.knowledge_base_id or create_knowledge_base(client)
        if args.upload_document or args.knowledge_base_id is None:
            document_id = upload_document(client, knowledge_base_id, args.document)
            wait_for_document(client, knowledge_base_id, document_id, args.poll_seconds)

        results = []
        for index, case in enumerate(cases, start=1):
            result = ask_case_with_retries(client, knowledge_base_id, index, case["question"], args.case_retries)
            result.update(score_answer(result["answer"], case))
            result["case"] = case
            results.append(result)
            print_case(index, len(cases), result)

    print_summary(results)
    if args.results_csv:
        write_results_csv(results, args.results_csv)
    if args.print_failures:
        print_failures(results, args.failures_limit)
    if args.failures_csv:
        write_failures_csv(results, args.failures_csv)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate enterprise KB RAG quality and latency through the HTTP API.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--username", default="demo")
    parser.add_argument("--password", default="demo123456")
    parser.add_argument("--knowledge-base-id", type=int)
    parser.add_argument("--document", type=Path, default=DEFAULT_DOCUMENT)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--upload-document", action="store_true", help="Upload the document to the selected knowledge base before evaluating.")
    parser.add_argument("--timeout", type=float, default=90.0)
    parser.add_argument("--poll-seconds", type=int, default=90)
    parser.add_argument("--print-failures", action="store_true", help="Print failed cases with missing keywords and answer excerpts.")
    parser.add_argument("--failures-limit", type=int, default=30, help="Maximum failed cases to print when --print-failures is set.")
    parser.add_argument("--case-retries", type=int, default=2, help="Retries per case when the streaming answer fails.")
    parser.add_argument("--results-csv", type=Path, default=DEFAULT_RESULTS_CSV, help="Write all case results to CSV. Use empty string to skip.")
    parser.add_argument("--failures-csv", type=Path, default=DEFAULT_FAILURES_CSV, help="Write failed cases to CSV. Use empty string to skip.")
    return parser.parse_args()


def load_cases(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as file:
        cases = json.load(file)
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"评测集为空：{path}")
    return cases


def login(client: httpx.Client, username: str, password: str) -> str:
    response = client.post("/auth/login", json={"username": username, "password": password})
    response.raise_for_status()
    return str(response.json()["access_token"])


def create_knowledge_base(client: httpx.Client) -> int:
    response = client.post(
        "/knowledge-bases",
        json={"name": f"RAG 自动评测 {time.strftime('%Y%m%d-%H%M%S')}", "description": "由 scripts/evaluate_rag.py 创建"},
    )
    response.raise_for_status()
    return int(response.json()["id"])


def upload_document(client: httpx.Client, knowledge_base_id: int, document_path: Path) -> int:
    if not document_path.exists():
        raise FileNotFoundError(f"评测文档不存在：{document_path}")
    with document_path.open("rb") as file:
        response = client.post(
            f"/knowledge-bases/{knowledge_base_id}/documents",
            files={"file": (document_path.name, file, "text/plain")},
        )
    response.raise_for_status()
    return int(response.json()["id"])


def wait_for_document(client: httpx.Client, knowledge_base_id: int, document_id: int, poll_seconds: int) -> None:
    deadline = time.perf_counter() + poll_seconds
    last_status = "processing"
    while time.perf_counter() < deadline:
        response = client.get(f"/knowledge-bases/{knowledge_base_id}/documents", params={"limit": 200, "offset": 0})
        response.raise_for_status()
        documents = response.json()
        document = next((item for item in documents if int(item["id"]) == document_id), None)
        if document:
            last_status = document["status"]
            if last_status == "success":
                return
            if last_status == "failed":
                raise RuntimeError(document.get("error_message") or "文档处理失败")
        time.sleep(1.5)
    raise TimeoutError(f"等待文档处理超时，最后状态：{last_status}")


def create_session(client: httpx.Client, knowledge_base_id: int, title: str) -> int:
    response = client.post("/chat/sessions", json={"knowledge_base_id": knowledge_base_id, "title": title})
    response.raise_for_status()
    return int(response.json()["id"])


def ask_case_with_retries(client: httpx.Client, knowledge_base_id: int, index: int, question: str, retries: int) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(max(0, retries) + 1):
        session_id = create_session(client, knowledge_base_id, f"RAG 评测 {index}" if attempt == 0 else f"RAG 评测 {index} retry {attempt}")
        try:
            return ask_stream(client, session_id, question)
        except Exception as exc:
            last_error = exc
            if attempt >= retries:
                break
            wait_seconds = min(8.0, 1.5 * (attempt + 1))
            print(f"[{index:02d}] RETRY {attempt + 1}/{retries} after error: {exc}")
            time.sleep(wait_seconds)
    raise RuntimeError(f"题目 {index} 重试后仍失败：{last_error}") from last_error


def ask_stream(client: httpx.Client, session_id: int, question: str) -> dict[str, Any]:
    started = time.perf_counter()
    first_token_ms: float | None = None
    done_payload: dict[str, Any] | None = None
    answer_parts: list[str] = []

    with client.stream("POST", f"/chat/sessions/{session_id}/messages/stream", json={"question": question}) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line or not line.startswith("data:"):
                continue
            payload = json.loads(line.removeprefix("data:").strip())
            event_type = payload.get("type")
            if event_type == "token":
                if first_token_ms is None:
                    first_token_ms = (time.perf_counter() - started) * 1000
                answer_parts.append(str(payload.get("content", "")))
            elif event_type == "error":
                raise RuntimeError(payload.get("message") or "流式问答失败")
            elif event_type == "done":
                done_payload = payload

    total_ms = (time.perf_counter() - started) * 1000
    if done_payload is None:
        raise RuntimeError("流式问答未返回 done 事件")
    answer = str(done_payload.get("answer") or "".join(answer_parts))
    metrics = done_payload.get("metrics") or {}
    return {
        "question": question,
        "answer": answer,
        "first_token_ms": first_token_ms or total_ms,
        "total_ms": total_ms,
        "retrieval_ms": float(metrics.get("retrieval_ms", 0.0)),
        "generation_ms": float(metrics.get("generation_ms", 0.0)),
        "generation_mode": str(metrics.get("generation_mode", "")),
        "llm_used": bool(metrics.get("llm_used", False)),
        "metrics": metrics,
    }


def score_answer(answer: str, case: dict[str, Any]) -> dict[str, Any]:
    keywords = list(case.get("expected_keywords") or [])
    normalized_answer = normalize_for_match(answer)
    hits = [keyword for keyword in keywords if normalize_for_match(str(keyword)) in normalized_answer]
    missing = [keyword for keyword in keywords if keyword not in hits]
    expect_refusal = bool(case.get("expect_refusal", False))
    refusal_hit = "知识库中未找到相关依据" in answer
    min_hits = int(case.get("min_hits") or len(keywords))
    strict_pass = refusal_hit if expect_refusal else len(hits) == len(keywords)
    relaxed_pass = refusal_hit if expect_refusal else len(hits) >= min_hits
    return {
        "keyword_hits": len(hits),
        "keyword_total": len(keywords),
        "hit_keywords": hits,
        "missing_keywords": missing,
        "strict_pass": strict_pass,
        "relaxed_pass": relaxed_pass,
    }


def normalize_for_match(text: str) -> str:
    return re.sub(r"\s+", "", text.lower())


def print_case(index: int, total: int, result: dict[str, Any]) -> None:
    case = result["case"]
    mark = "PASS" if result["relaxed_pass"] else "FAIL"
    print(
        f"[{index:02d}/{total:02d}] {mark} {case['category']} | "
        f"{result['keyword_hits']}/{result['keyword_total']} | "
        f"mode {result.get('generation_mode') or '-'} | llm {result.get('llm_used')} | "
        f"TTFT {result['first_token_ms']:.0f}ms | total {result['total_ms']:.0f}ms | retrieval {result['retrieval_ms']:.1f}ms"
    )


def print_summary(results: list[dict[str, Any]]) -> None:
    total = len(results)
    strict = sum(1 for item in results if item["strict_pass"])
    relaxed = sum(1 for item in results if item["relaxed_pass"])
    total_ms = [item["total_ms"] for item in results]
    first_ms = [item["first_token_ms"] for item in results]
    retrieval_ms = [item["retrieval_ms"] for item in results]
    llm_used = sum(1 for item in results if item.get("llm_used"))

    print("\n总体结果")
    print(f"- 严格关键词自动判定：{strict} / {total}，通过率 {strict / total:.1%}")
    print(f"- 宽松命中判定：{relaxed} / {total}，通过率 {relaxed / total:.1%}")
    print(f"- 端到端平均耗时：{statistics.mean(total_ms):.0f}ms")
    print(f"- 首 Token 平均时间：{statistics.mean(first_ms):.0f}ms")
    print(f"- 检索平均耗时：{statistics.mean(retrieval_ms):.1f}ms")
    print(f"- 调用大模型：{llm_used} / {total}，占比 {llm_used / total:.1%}")

    print("\n分类结果")
    categories = sorted({item["case"]["category"] for item in results})
    for category in categories:
        items = [item for item in results if item["case"]["category"] == category]
        passed = sum(1 for item in items if item["relaxed_pass"])
        print(f"- {category}：{passed} / {len(items)}")


def print_failures(results: list[dict[str, Any]], limit: int) -> None:
    failed = [item for item in results if not item["relaxed_pass"]]
    if not failed:
        print("\n失败明细\n- 无")
        return

    print(f"\n失败明细（显示 {min(len(failed), limit)} / {len(failed)}）")
    for index, item in enumerate(failed[: max(0, limit)], start=1):
        case = item["case"]
        answer = re.sub(r"\s+", " ", item["answer"]).strip()
        if len(answer) > 220:
            answer = f"{answer[:220]}..."
        print(
            f"- #{index} {case['category']} | 命中 {item['keyword_hits']}/{item['keyword_total']} | "
            f"问题：{case['question']}"
        )
        print(f"  缺失关键词：{', '.join(map(str, item['missing_keywords'])) or '无'}")
        print(f"  命中关键词：{', '.join(map(str, item['hit_keywords'])) or '无'}")
        print(f"  答案摘要：{answer or '<empty>'}")


def write_results_csv(results: list[dict[str, Any]], path: Path) -> None:
    if not str(path):
        return
    _write_csv(path, results)


def write_failures_csv(results: list[dict[str, Any]], path: Path) -> None:
    if not str(path):
        return
    _write_csv(path, [item for item in results if not item["relaxed_pass"]])


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "category",
        "question",
        "strict_pass",
        "relaxed_pass",
        "keyword_hits",
        "keyword_total",
        "hit_keywords",
        "missing_keywords",
        "generation_mode",
        "llm_used",
        "first_token_ms",
        "total_ms",
        "retrieval_ms",
        "generation_ms",
        "answer",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for item in rows:
            case = item["case"]
            writer.writerow(
                {
                    "category": case.get("category", ""),
                    "question": case.get("question", item.get("question", "")),
                    "strict_pass": item.get("strict_pass", ""),
                    "relaxed_pass": item.get("relaxed_pass", ""),
                    "keyword_hits": item.get("keyword_hits", ""),
                    "keyword_total": item.get("keyword_total", ""),
                    "hit_keywords": "、".join(map(str, item.get("hit_keywords") or [])),
                    "missing_keywords": "、".join(map(str, item.get("missing_keywords") or [])),
                    "generation_mode": item.get("generation_mode", ""),
                    "llm_used": item.get("llm_used", ""),
                    "first_token_ms": item.get("first_token_ms", ""),
                    "total_ms": item.get("total_ms", ""),
                    "retrieval_ms": item.get("retrieval_ms", ""),
                    "generation_ms": item.get("generation_ms", ""),
                    "answer": item.get("answer", ""),
                }
            )


if __name__ == "__main__":
    main()

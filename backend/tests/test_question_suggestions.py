from app.services.question_suggestion_service import SuggestionSource, build_fallback_suggestions


def test_fallback_suggestions_are_based_on_sources():
    suggestions = build_fallback_suggestions(
        [
            SuggestionSource(
                document_name="员工手册.txt",
                content="员工请假需要提前提交申请，并由直属主管审批。审批通过后方可休假。",
            )
        ],
        limit=3,
    )

    assert suggestions
    assert suggestions[0].source_document == "员工手册.txt"
    assert any("员工手册.txt" in item.question or "请假" in item.question for item in suggestions)

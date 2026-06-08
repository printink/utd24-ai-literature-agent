from app.services.ai_analysis_service import _append_continuation


def test_append_continuation_removes_overlap():
    existing = "第一段内容已经写到这里，并且最后一句是重要结论"
    new_chunk = "重要结论，同时继续补充后续分析。"

    combined = _append_continuation(existing, new_chunk)

    assert combined == "第一段内容已经写到这里，并且最后一句是重要结论，同时继续补充后续分析。"


def test_append_continuation_adds_newline_when_no_overlap():
    existing = "第一段内容。"
    new_chunk = "第二段内容。"

    combined = _append_continuation(existing, new_chunk)

    assert combined == "第一段内容。\n第二段内容。"

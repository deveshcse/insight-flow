from app.agents.suggestions import _append_current_ask
from app.services.agui_service.chat_path import format_conversational_answer


def test_append_current_ask_avoids_self_duplicate() -> None:
    asked = ["What is total sales by Gender?"]
    out = _append_current_ask(asked, "What is total sales by Gender?")
    assert out == asked
    out2 = _append_current_ask(asked, "fuck you")
    assert out2 == [*asked, "fuck you"]


def test_conversational_answers_skip_analysis_language() -> None:
    hi = format_conversational_answer(
        question="hi", filenames=["retail.csv"]
    )
    assert "InsightFlow" in hi
    assert "row 521" not in hi.lower()

    abuse = format_conversational_answer(
        question="fuck you", filenames=["retail.csv"]
    )
    assert "analyze" in abuse.lower()
    assert "Electronics" not in abuse

    unsure = format_conversational_answer(
        question="i dont know", filenames=["retail.csv"]
    )
    assert "suggested" in unsure.lower() or "specific" in unsure.lower()

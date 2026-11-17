from app.agents.intent import classify_question_intent


def test_suggest_questions_intent() -> None:
    assert classify_question_intent("suggest questions") == "suggest_questions"
    assert classify_question_intent("What should I ask?") == "suggest_questions"
    assert classify_question_intent("give me some starter questions") == (
        "suggest_questions"
    )


def test_analysis_intent() -> None:
    assert classify_question_intent("What is the total amount?") == "analysis"
    assert classify_question_intent("top 5 customers by sales") == "analysis"
    assert classify_question_intent("") == "analysis"

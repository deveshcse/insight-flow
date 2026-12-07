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
    assert (
        classify_question_intent(
            "What is the total sales amount for each Gender?"
        )
        == "analysis"
    )


def test_conversational_intent() -> None:
    assert classify_question_intent("hi") == "conversational"
    assert classify_question_intent("hello") == "conversational"
    assert classify_question_intent("fuck you") == "conversational"
    assert classify_question_intent("i dont know") == "conversational"
    assert classify_question_intent("idk") == "conversational"
    assert classify_question_intent("thanks") == "conversational"
    assert classify_question_intent("what can you do") == "conversational"

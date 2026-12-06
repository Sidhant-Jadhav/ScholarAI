from rag.question_bank import extract_questions, select_module


def test_extract_multiline_questions_modules_and_marks():
    text = """Module 2
1. Explain distance vector routing.
Compare it with link state routing. (8 marks)
2. Define a router. [2 marks]
Module 3
1. Explain congestion control (10 marks)
"""
    result = extract_questions(text)
    assert len(result) == 3
    assert result[0].module == "2"
    assert result[0].marks == 8
    assert "Compare it" in result[0].text
    assert result[2].module == "3"
    assert result[2].marks == 10


def test_missing_module_and_marks_are_not_invented():
    question = extract_questions("1. What is a packet?")[0]
    assert question.module is None
    assert question.marks is None
    assert select_module([question], "1") == []

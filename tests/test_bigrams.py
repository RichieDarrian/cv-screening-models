from cvmodel.preprocessing import adjacent_bigrams, tfidf_text


def test_bigrams_do_not_cross_lines_or_sentences():
    text = "Built models with 95% accuracy.\nCollaborated with QA teams"
    assert tfidf_text(text).splitlines() == ["built models accuracy", "collaborated qa teams"]


def test_list_items_and_words_joined_by_and_are_not_adjacent():
    pairs = adjacent_bigrams("Skills: Python, JavaScript. Developed and deployed machine learning models on CI/CD")
    assert "machine learning" in pairs
    assert "python javascript" not in pairs
    assert "developed deployed" not in pairs

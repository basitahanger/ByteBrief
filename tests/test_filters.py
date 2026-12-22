from src.filters import filter_articles, match_keywords


def test_case_insensitive_without_repeats():
    assert match_keywords("PYTHON and python", ["Python", "python"]) == ["Python"]


def test_phrases_and_whole_words():
    assert match_keywords("A machine-learning guide", ["Machine Learning"]) == ["Machine Learning"]
    assert match_keywords("JavaScript tips", ["Java"]) == []


def test_filter_keeps_matches_without_changing_input():
    articles = [{"title": "Python automation"}, {"title": "Gardening"}]
    result = filter_articles(articles, ["Python", "Automation"])
    assert len(result) == 1 and result[0]["keywords"] == "Python, Automation"
    assert "keywords" not in articles[0]

"""Keep only the articles whose titles match the keywords."""

import re


def match_keywords(title: str, keywords: list[str]) -> list[str]:
    """Return the keywords found in a title (ignores upper/lower case).

    Whole words only, so "Java" does not match "JavaScript". The words of a
    phrase may be joined by spaces or hyphens ("Machine-Learning").
    """
    matches: list[str] = []
    for keyword in keywords:
        words = [re.escape(word) for word in keyword.split()]
        if not words:
            continue
        pattern = r"(?<!\w)" + r"[\s\-]+".join(words) + r"(?!\w)"
        already = keyword.lower() in (match.lower() for match in matches)
        if not already and re.search(pattern, title, re.IGNORECASE):
            matches.append(keyword)
    return matches


def filter_articles(articles: list[dict], keywords: list[str]) -> list[dict]:
    """Return copies of the matching articles with a "keywords" field added."""
    results = []
    for article in articles:
        found = match_keywords(article.get("title", ""), keywords)
        if found:
            results.append({**article, "keywords": ", ".join(found)})
    return results

from app.services.keyword_search_service import expand_query


def test_expand_reciprocal_rank_fusion():
    result = expand_query("How does Reciprocal Rank Fusion work?")

    assert result == "(How does Reciprocal Rank Fusion work?) OR RRF"


def test_expand_query_is_case_insensitive():
    result = expand_query("how does reciprocal rank fusion work?")

    assert result == "(how does reciprocal rank fusion work?) OR RRF"


def test_does_not_duplicate_existing_abbreviation():
    result = expand_query("How does Reciprocal Rank Fusion (RRF) work?")

    assert result == "How does Reciprocal Rank Fusion (RRF) work?"


def test_unrelated_query_remains_unchanged():
    query = "How does PostgreSQL work?"

    result = expand_query(query)

    assert result == query
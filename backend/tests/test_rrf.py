from app.domain.rrf import rrf


def test_single_list_scores():
    result = rrf([["a", "b", "c"]], k=60)
    assert [doc_id for doc_id, _ in result] == ["a", "b", "c"]
    assert abs(result[0][1] - 1 / 61) < 1e-9
    assert abs(result[1][1] - 1 / 62) < 1e-9
    assert abs(result[2][1] - 1 / 63) < 1e-9


def test_fusion_sums_reciprocal_ranks():
    result = dict(rrf([["a", "b"], ["b", "a"]], k=60))
    assert abs(result["a"] - (1 / 61 + 1 / 62)) < 1e-9
    assert abs(result["b"] - (1 / 62 + 1 / 61)) < 1e-9


def test_doc_in_both_lists_beats_single_list_top():
    result = rrf([["a", "x"], ["b", "x"]], k=60)
    assert result[0][0] == "x"


def test_empty_lists():
    assert rrf([]) == []
    assert rrf([[], []]) == []


def test_deterministic_tie_break():
    first = rrf([["a", "b"], ["b", "a"]])
    second = rrf([["a", "b"], ["b", "a"]])
    assert first == second
    assert [d for d, _ in first] == ["a", "b"]


def test_custom_k():
    result = dict(rrf([["a"]], k=1))
    assert abs(result["a"] - 0.5) < 1e-9
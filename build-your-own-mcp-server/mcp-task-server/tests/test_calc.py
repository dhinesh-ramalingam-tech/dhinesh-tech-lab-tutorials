import pytest

from task_mcp.calc import safe_eval


@pytest.mark.parametrize(
    "expr, expected",
    [("2 + 3 * 4", 14), ("(2 + 3) * 4", 20), ("sqrt(144)", 12), ("-5 + 10", 5), ("2 ** 10", 1024)],
)
def test_maths(expr, expected):
    assert safe_eval(expr) == expected


@pytest.mark.parametrize(
    "expr", ["__import__('os').system('ls')", "open('x')", "a + 1", "2 ** 1000", "().__class__"]
)
def test_rejects_dangerous_input(expr):
    with pytest.raises(ValueError):
        safe_eval(expr)

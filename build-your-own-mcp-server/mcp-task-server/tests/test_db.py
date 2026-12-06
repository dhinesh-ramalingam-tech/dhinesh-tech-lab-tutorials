import pytest

from task_mcp.db import TaskStore


@pytest.fixture
def store():
    return TaskStore(":memory:")


def test_add_and_get(store):
    task = store.add("Record MCP video", "high", "2026-12-31")
    assert task.id == 1
    assert task.priority == "high"
    assert store.get(1).title == "Record MCP video"


def test_validation(store):
    with pytest.raises(ValueError):
        store.add("   ")
    with pytest.raises(ValueError):
        store.add("x", priority="urgent")
    with pytest.raises(ValueError):
        store.add("x", due_date="31-12-2026")


def test_list_sorted_by_priority(store):
    store.add("low one", "low")
    store.add("high one", "high")
    store.add("medium one")
    assert [t.title for t in store.list()] == ["high one", "medium one", "low one"]


def test_complete_and_filter(store):
    a = store.add("a")
    store.add("b")
    store.complete(a.id)
    assert [t.title for t in store.list("done")] == ["a"]
    assert [t.title for t in store.list("pending")] == ["b"]


def test_delete_and_search(store):
    store.add("Write README")
    store.add("Upload thumbnail")
    assert [t.title for t in store.search("thumb")] == ["Upload thumbnail"]
    assert store.delete(1) is True
    assert store.delete(99) is False


def test_stats(store):
    store.add("old", "high", "2000-01-01")
    done = store.add("finished")
    store.complete(done.id)
    s = store.stats()
    assert s == {"total": 2, "done": 1, "pending": 1, "high_priority_pending": 1, "overdue": 1}

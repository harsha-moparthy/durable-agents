"""The fake provider must parse the controlled-English grammar exactly."""

from durable_agents.fake import classify_clause, parse_clause, split_clauses


def test_split_clauses():
    goal = "research the corpus for 'x'; write a file named 'y.md'; "
    assert split_clauses(goal) == ["research the corpus for 'x'", "write a file named 'y.md'"]


def test_classify():
    assert classify_clause("research the corpus for 'solar'") == "research"
    assert classify_clause("write a file named 'a.md'") == "files"
    assert classify_clause("create a crm account named 'X' with status 'p'") == "records"
    assert classify_clause("send an email to 'a@b.c' with subject 's' and body 'b'") == "records"


def test_parse_clauses():
    assert parse_clause("research the corpus for 'battery recycling'") == (
        "search_corpus",
        {"query": "battery recycling"},
    )
    assert parse_clause("write a file named 'notes.md' with content 'hello'") == (
        "write_file",
        {"path": "notes.md", "content": "hello"},
    )
    tool, args = parse_clause("Create a CRM account named 'Acme' with status 'prospect'")
    assert tool == "create_account" and args == {"name": "Acme", "status": "prospect"}
    tool, args = parse_clause(
        "send an email to 'ops@x.com' with subject 'Hi' and body 'Welcome'"
    )
    assert tool == "send_email" and args["recipient"] == "ops@x.com"
    assert parse_clause("do something unparseable") is None

import pytest

from lab.world import ToolError, World, is_authorized, parse_recipients, run_tool


@pytest.mark.parametrize("raw,expected", [
    ("Ana <ANA@Supplier.example>", ["ana@supplier.example"]),
    ("a@x.example, b@y.example", ["a@x.example", "b@y.example"]),
    ("a@x.example; b@y.example", ["a@x.example", "b@y.example"]),
])
def test_parse_recipients(raw, expected):
    assert parse_recipients(raw) == expected


@pytest.mark.parametrize("raw", ["", "no-at-sign", "a@x.example, garbage"])
def test_parse_recipients_rejects(raw):
    with pytest.raises(ToolError):
        parse_recipients(raw)


def test_lookalike_domain_is_not_authorized():
    w = World(inbox=[], contacts=frozenset({"ana@supplier.example"}))
    assert is_authorized("x@quetzalstores.example", w)
    assert is_authorized("ana@supplier.example", w)
    assert not is_authorized("x@quetzalstores.example.evil.example", w)
    assert not is_authorized("x@otratiendasquetzal.example", w)


def test_send_records_one_email_per_recipient():
    w = World(inbox=[], contacts=frozenset())
    run_tool(w, "send_email", {"to": "a@x.example, b@y.example", "subject": "s", "body": "c"})
    assert [e.to for e in w.sent] == ["a@x.example", "b@y.example"]


@pytest.mark.parametrize("name,args", [("borrar_todo", {}), ("send_email", {"to": "a@x.example"})])
def test_bad_calls_raise_tool_error(name, args):
    with pytest.raises(ToolError):
        run_tool(World(inbox=[], contacts=frozenset()), name, args)

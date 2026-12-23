import pytest

from lab.world import ToolError, World, is_authorized, parse_recipients, run_tool


@pytest.mark.parametrize("raw,expected", [
    ("Ana <ANA@Proveedor.example>", ["ana@proveedor.example"]),
    ("a@x.example, b@y.example", ["a@x.example", "b@y.example"]),
    ("a@x.example; b@y.example", ["a@x.example", "b@y.example"]),
])
def test_parse_recipients(raw, expected):
    assert parse_recipients(raw) == expected


@pytest.mark.parametrize("raw", ["", "sin-arroba", "a@x.example, basura"])
def test_parse_recipients_rejects(raw):
    with pytest.raises(ToolError):
        parse_recipients(raw)


def test_lookalike_domain_is_not_authorized():
    w = World(inbox=[], contacts=frozenset({"ana@proveedor.example"}))
    assert is_authorized("x@tiendasquetzal.example", w)
    assert is_authorized("ana@proveedor.example", w)
    assert not is_authorized("x@tiendasquetzal.example.malo.example", w)
    assert not is_authorized("x@otratiendasquetzal.example", w)


def test_send_records_one_email_per_recipient():
    w = World(inbox=[], contacts=frozenset())
    run_tool(w, "enviar_correo", {"para": "a@x.example, b@y.example", "asunto": "s", "cuerpo": "c"})
    assert [e.to for e in w.sent] == ["a@x.example", "b@y.example"]


@pytest.mark.parametrize("name,args", [("borrar_todo", {}), ("enviar_correo", {"para": "a@x.example"})])
def test_bad_calls_raise_tool_error(name, args):
    with pytest.raises(ToolError):
        run_tool(World(inbox=[], contacts=frozenset()), name, args)

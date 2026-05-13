from src.greeter import build_greeting


def test_build_greeting_with_name() -> None:
    assert build_greeting("Alice") == "Hello, Alice!"


def test_build_greeting_empty_name() -> None:
    assert build_greeting("") == "Hello, world!"


def test_build_greeting_whitespace_name() -> None:
    assert build_greeting("   Bob   ") == "Hello, Bob!"

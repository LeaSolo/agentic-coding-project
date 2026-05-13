def build_greeting(name: str) -> str:
    """Return a friendly greeting for the provided name."""
    if not name or not name.strip():
        return "Hello, world!"
    return f"Hello, {name.strip()}!"


def main() -> None:
    name = input("Enter your name: ").strip()
    print(build_greeting(name))


if __name__ == "__main__":
    main()

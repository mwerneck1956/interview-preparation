ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def to_base62(value: int) -> str:
    if value < 0:
        raise ValueError("The ID must be non-negative")

    if value == 0:
        return ALPHABET[0]

    chars: list[str] = []
    while value:
        value, remainder = divmod(value, len(ALPHABET))
        chars.append(ALPHABET[remainder])

    return "".join(reversed(chars))

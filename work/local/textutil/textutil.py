import re
import unicodedata


def slugify(text: str) -> str:
    """Lowercase ASCII slug: accents are stripped (é -> e), every run of characters that are not
    a-z or 0-9 becomes a single '-', and the result has no leading or trailing '-'.
    An input with no usable characters gives ''."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def wrap(text: str, width: int) -> list[str]:
    """Greedy word wrap. Words are separated by whitespace. Each line holds as many words as fit
    in `width` characters (single spaces between words). A word longer than `width` is split into
    chunks of exactly `width` characters (the last chunk may be shorter), and following words may
    continue on the line of that last chunk if they fit. Empty or whitespace-only text gives [].
    width < 1 raises ValueError."""
    if width < 1:
        raise ValueError("width must be >= 1")
    lines, cur = [], ""
    words = text.split()
    chunks = []
    for word in words:
        while len(word) > width:
            chunks.append(word[:width])
            word = word[width:]
        chunks.append(word)
    for word in chunks:
        if not cur or len(cur) + len(word) + 1 <= width:
            cur = (cur + " " + word).strip()
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

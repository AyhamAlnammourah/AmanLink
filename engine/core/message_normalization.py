"""Request-only matching normalization with exact original code-point offsets."""
import unicodedata


def ignorable(char):
    code = ord(char)
    return char in ('\u0640', '\u200b', '\u200c', '\u200d') or (
        unicodedata.category(char).startswith('M') and
        (0x0610 <= code <= 0x061a or 0x064b <= code <= 0x065f or code == 0x0670 or 0x06d6 <= code <= 0x06ed))


def normalize_with_spans(text):
    chars, spans = [], []
    for index, original in enumerate(text):
        if ignorable(original):
            continue
        for char in unicodedata.normalize('NFKD', original).casefold():
            if ignorable(char):
                continue
            char = {'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا'}.get(char, char)
            if 0x0660 <= ord(char) <= 0x0669 or 0x06f0 <= ord(char) <= 0x06f9:
                char = str(unicodedata.digit(char))
            chars.append(char)
            spans.append((index, index+1))
    return ''.join(chars), spans


def original_span(text, spans, start, end):
    left, right = spans[start][0], spans[end-1][1]
    while right < len(text) and ignorable(text[right]):
        right += 1
    return left, right


def normalize_phone(value):
    normalized, _ = normalize_with_spans(value)
    digits = ''.join(char for char in normalized if char.isascii() and char.isdigit())
    if normalized.strip().startswith('00'):
        return '+' + digits[2:]
    if normalized.strip().startswith('+'):
        return '+' + digits
    if len(digits) == 10 and digits.startswith('07'):
        return '+962' + digits[1:]
    if len(digits) == 9 and digits.startswith('06'):
        return '+962' + digits[1:]
    return digits

import string

def normalize_answer(s: str) -> str:
    s = s.lower()
    s = ''.join(ch for ch in s if ch not in string.punctuation)
    # заменяем любые последовательности пробелов на один пробел
    s = ' '.join(s.split())
    return s

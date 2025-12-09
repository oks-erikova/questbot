def pluralize(n, form1: str, form2: str, form5: str) -> str:
    """
    Выбирает правильную форму слова по числу n.

    form1 — форма для 1:  "попытка", "балл"
    form2 — форма для 2:  "попытки", "балла"
    form5 — форма для 5:  "попыток", "баллов"
    """
    try:
        n_int = int(n)
    except (TypeError, ValueError):
        # не смогли распарсить число — берём форму "как для 2"
        return form2
    n_abs = abs(n_int)
    last_two = n_abs % 100
    last_one = n_abs % 10

    if 11 <= last_two <= 14:
        return form5
    if last_one == 1:
        return form1
    if 2 <= last_one <= 4:
        return form2
    return form5
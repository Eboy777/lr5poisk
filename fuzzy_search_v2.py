def normalize(text):
    return " ".join(text.lower().split())


def trigrams(text):
    if len(text) < 3:
        return {text} if text else set()
    return {text[i : i + 3] for i in range(len(text) - 2)}


def levenshtein(a, b):
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(cur[-1] + 1, prev[j] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def diff_ratio(a, b):
    return levenshtein(a, b) / max(len(a), len(b), 1)


def load_db(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            i, name = line.split("|", 1)
            norm = normalize(name)
            rows.append((int(i), name.strip(), norm, set(norm.split())))
    return rows


def build_indexes(rows):
    exact = {}
    grams = {}
    for i, _, norm, _ in rows:
        exact.setdefault(norm, []).append(i)
        for g in trigrams(norm):
            grams.setdefault(g, set()).add(i)
    return exact, grams


def find_by_words(query, rows):
    q_words = normalize(query).split()
    if not q_words:
        return []
    result = []
    for i, _, _, words in rows:
        if all(any(qw in w for w in words) for qw in q_words):
            result.append(i)
    return sorted(result)


def find_one_word_with_typos(query, rows, max_diff):
    q_words = normalize(query).split()
    if len(q_words) != 1:
        return []
    q_word = q_words[0]

    result = []
    for i, _, _, words in rows:
        for w in words:
            dist = levenshtein(q_word, w)
            ratio = dist / max(len(q_word), len(w), 1)
            if ratio < max_diff or dist == 1:
                result.append(i)
                break
    return sorted(result)


def find_ids(query, rows, exact, grams, max_diff=0.15):
    q = normalize(query)
    if not q:
        return []
    if q in exact:
        return exact[q]

    #  сначала ищем по словам. Если нашли, не переключаемся на нечеткий поиск.
    word_ids = find_by_words(q, rows)
    if word_ids:
        return word_ids

    # Для запроса из одного слова поиск с опечаткой.
    one_word_typo_ids = find_one_word_with_typos(q, rows, max_diff)
    if one_word_typo_ids:
        return one_word_typo_ids

    row_by_id = {i: norm for i, _, norm, _ in rows}
    cand = set()
    for g in trigrams(q):
        cand.update(grams.get(g, set()))

    result = []
    for i in cand:
        if diff_ratio(q, row_by_id[i]) < max_diff:
            result.append(i)
    return sorted(result)


def main():
    rows = load_db("test_products_db.txt")
    exact, grams = build_indexes(rows)
    names = {i: name for i, name, _, _ in rows}

    print("V2 поиск по словам. Введите строку (0 для выхода).")
    while True:
        q = input("> ").strip()
        if q == "0":
            print("Выход.")
            return
        ids = find_ids(q, rows, exact, grams)
        if not ids:
            print("Совпадений нет")
            continue
        print("ID:", ids)
        for i in ids:
            print(f"{i}: {names[i]}")


if __name__ == "__main__":
    main()

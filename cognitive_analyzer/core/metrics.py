import math
import re
from collections import Counter


def count_syllables_russian(word):
    """Подсчёт слогов только по кириллическим гласным."""
    vowels = set('аеёиоуыэюя')
    return sum(1 for c in word.lower() if c in vowels)


def calculate_metrics(sentences, words, lemmas):
    if not sentences or not words:
        return None, "Нет валидных предложений или слов."

    asl = len(words) / len(sentences)

    # Учитываем только кириллические слова для расчёта AWLS
    cyrillic_words = [w for w in words if re.search(r'[а-яё]', w, re.IGNORECASE)]
    if cyrillic_words:
        total_syllables = sum(count_syllables_russian(w) for w in cyrillic_words)
        awls = total_syllables / len(cyrillic_words)
    else:
        awls = 0.0

    unique_lemmas = len(set(lemmas))
    ttr = unique_lemmas / len(lemmas) if lemmas else 0.0

    lemma_counts = Counter(lemmas)
    total_lemmas = len(lemmas)
    entropy = 0.0
    for count in lemma_counts.values():
        p = count / total_lemmas
        if p > 0:
            entropy -= p * math.log2(p)

    return {
        "ASL": asl,
        "AWLS": awls,
        "TTR": ttr,
        "H": entropy
    }, None
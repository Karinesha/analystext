from razdel import tokenize, sentenize
import pymorphy2

morph = pymorphy2.MorphAnalyzer()


def preprocess(text):
    """Разбивает текст на предложения и слова, возвращает леммы."""
    try:
        sentences = [s.text.strip() for s in sentenize(text) if s.text.strip()]
        if not sentences:
            return [], [], []

        words = [t.text for t in tokenize(text) if t.text.strip()]

        lemmas = []
        for w in words:
            parsed = morph.parse(w)
            lemmas.append(parsed[0].normal_form if parsed else w.lower())

        return sentences, words, lemmas
    except Exception:
        # Возвращаем пустые списки для единообразия типов.
        # Основной поток в app.py корректно обработает пустой результат.
        return [], [], []
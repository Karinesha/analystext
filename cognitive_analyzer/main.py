import os
import json
from core.reader import read_file
from core.preprocessor import preprocess
from core.metrics import calculate_metrics
from core.aggregator import calculate_ipkn
from reporter import setup_logging, save_results
import logging


def load_config(path="config.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def process_directory(config):
    input_dir = config["paths"]["input_dir"]
    if not os.path.exists(input_dir):
        print(f"Ошибка: Папка '{input_dir}' не найдена. Создайте её и добавьте документы.")
        return []

    files = [f for f in os.listdir(input_dir) if f.endswith(('.txt', '.docx'))]
    if not files:
        print("В папке нет файлов .txt или .docx.")
        return []

    results = []
    for filename in files:
        filepath = os.path.join(input_dir, filename)
        logging.info(f"Обработка: {filename}")

        text, err = read_file(filepath)
        if err:
            logging.warning(f"{filename}: {err}")
            continue

        sentences, words, lemmas = preprocess(text)
        if not words:
            logging.warning(f"{filename}: Не удалось извлечь слова.")
            continue

        metrics, err = calculate_metrics(sentences, words, lemmas)
        if err:
            logging.warning(f"{filename}: {err}")
            continue

        ipkn, zone, _ = calculate_ipkn(metrics, config)

        results.append({
            "filename": filename,
            "ASL": round(metrics["ASL"], 2),
            "AWLS": round(metrics["AWLS"], 2),
            "TTR": round(metrics["TTR"], 2),
            "H": round(metrics["H"], 2),
            "ИПКН": round(ipkn, 2),
            "zone": zone
        })
        logging.info(f"{filename}: ИПКН={ipkn:.2f}, Зона={zone}")

    return results


def main():
    config = load_config()
    setup_logging(config["paths"]["log_file"])
    print("🔍 Запуск анализа когнитивной нагрузки...")

    results = process_directory(config)

    if results:
        save_results(results, config["paths"]["output_csv"])
        print(f"✅ Готово! Обработано файлов: {len(results)}")
        print(f" Результаты: {config['paths']['output_csv']}")
        print(f"📝 Лог: {config['paths']['log_file']}")
    else:
        print("⚠️ Нет результатов для сохранения.")


if __name__ == "__main__":
    main()
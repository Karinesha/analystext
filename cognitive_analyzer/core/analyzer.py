def analyze_document(metrics, raw_metrics, config):
    """Генерирует подробный анализ документа с рекомендациями"""

    analysis = {
        "overall_score": "",
        "strengths": [],
        "weaknesses": [],
        "recommendations": [],
        "detailed_analysis": {}
    }

    # Общий вердикт
    ipkn = raw_metrics.get("ИПКН", 0)
    if ipkn <= 0.4:
        analysis["overall_score"] = "✅ Документ соответствует требованиям удобочитаемости"
    elif ipkn <= 0.7:
        analysis["overall_score"] = "⚠️ Документ требует частичной доработки"
    else:
        analysis["overall_score"] = "❌ Документ перегружен, требуется серьезная редактура"

    # Анализ ASL (средняя длина предложения)
    asl = raw_metrics.get("ASL", 0)
    if asl > 30:
        analysis["weaknesses"].append(f"📝 Предложения слишком длинные (в среднем {asl:.1f} слов)")
        analysis["recommendations"].append(
            "Разбейте сложные предложения на более простые. Оптимальная длина: 15-20 слов")
        analysis["detailed_analysis"]["ASL"] = {
            "value": asl,
            "status": "critical" if asl > 40 else "warning",
            "description": "Синтаксическая сложность",
            "impact": "Длинные предложения затрудняют понимание, особенно в стрессовых условиях",
            "optimal": "15-25 слов"
        }
    elif asl > 25:
        analysis["weaknesses"].append(f"📝 Предложения длинноваты (в среднем {asl:.1f} слов)")
        analysis["recommendations"].append("Упростите синтаксические конструкции")
        analysis["detailed_analysis"]["ASL"] = {
            "value": asl,
            "status": "warning",
            "description": "Синтаксическая сложность",
            "impact": "Может затруднять быстрое восприятие информации",
            "optimal": "15-25 слов"
        }
    else:
        analysis["strengths"].append(f"✅ Оптимальная длина предложений ({asl:.1f} слов в среднем)")
        analysis["detailed_analysis"]["ASL"] = {
            "value": asl,
            "status": "good",
            "description": "Синтаксическая сложность",
            "impact": "Предложения легко воспринимаются",
            "optimal": "15-25 слов"
        }

    # Анализ TTR (лексическое разнообразие)
    ttr = raw_metrics.get("TTR", 0)
    if ttr > 0.7:
        analysis["weaknesses"].append("📚 Слишком много уникальных терминов без повторений")
        analysis["recommendations"].append("Добавьте пояснения к специализированным терминам или глоссарий")
        analysis["detailed_analysis"]["TTR"] = {
            "value": ttr,
            "status": "warning",
            "description": "Лексическое разнообразие",
            "impact": "Читателю сложно запомнить большое количество уникальных терминов",
            "optimal": "0.4-0.6"
        }
    elif ttr < 0.3:
        analysis["weaknesses"].append("📚 Много повторяющихся конструкций")
        analysis["recommendations"].append("Разнообразьте лексику, избегайте шаблонных фраз")
        analysis["detailed_analysis"]["TTR"] = {
            "value": ttr,
            "status": "warning",
            "description": "Лексическое разнообразие",
            "impact": "Текст может быть скучным и монотонным",
            "optimal": "0.4-0.6"
        }
    else:
        analysis["strengths"].append("✅ Хороший баланс терминологии и повторяемости")
        analysis["detailed_analysis"]["TTR"] = {
            "value": ttr,
            "status": "good",
            "description": "Лексическое разнообразие",
            "impact": "Текст легко читается и запоминается",
            "optimal": "0.4-0.6"
        }

    # Анализ энтропии
    entropy = raw_metrics.get("H", 0)
    if entropy > 10:
        analysis["weaknesses"].append("📊 Высокая информационная плотность")
        analysis["recommendations"].append("Добавьте структуру: подзаголовки, списки, выделения ключевых моментов")
        analysis["detailed_analysis"]["Entropy"] = {
            "value": entropy,
            "status": "warning",
            "description": "Информационная плотность",
            "impact": "Читателю сложно выделить главное среди равномерно распределенной информации",
            "optimal": "6-9"
        }
    else:
        analysis["strengths"].append("✅ Хорошая структура информации")
        analysis["detailed_analysis"]["Entropy"] = {
            "value": entropy,
            "status": "good",
            "description": "Информационная плотность",
            "impact": "Ключевые термины выделены повторением",
            "optimal": "6-9"
        }

    # Анализ AWLS (длина слов)
    awls = raw_metrics.get("AWLS", 0)
    if awls > 3.5:
        analysis["weaknesses"].append("🔤 Много сложных многосложных терминов")
        analysis["recommendations"].append(
            "Замените сложные термины на более простые или добавьте расшифровку аббревиатур")
        analysis["detailed_analysis"]["AWLS"] = {
            "value": awls,
            "status": "warning",
            "description": "Морфологическая сложность",
            "impact": "Сложные слова требуют дополнительных когнитивных ресурсов",
            "optimal": "2.0-3.0"
        }
    else:
        analysis["strengths"].append("✅ Терминология доступная для понимания")
        analysis["detailed_analysis"]["AWLS"] = {
            "value": awls,
            "status": "good",
            "description": "Морфологическая сложность",
            "impact": "Слова легко читаются и произносятся",
            "optimal": "2.0-3.0"
        }

    # Дополнительные рекомендации на основе комбинаций
    if asl > 25 and ttr > 0.6:
        analysis["recommendations"].append(
            "💡 Рассмотрите возможность создания краткой версии документа или памятки для оперативного использования")

    if ipkn > 0.7:
        analysis["recommendations"].append(
            "⚡ Приоритет: начните редактуру с самых длинных предложений и сложных терминов")

    return analysis
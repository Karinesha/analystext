def normalize(value, min_val, max_val):
    if max_val == min_val:
        return 0.5
    norm = (value - min_val) / (max_val - min_val)
    return max(0.0, min(1.0, norm))  # Ограничиваем диапазон [0, 1]


def calculate_ipkn(metrics, config):
    weights = config["weights"]
    bounds = config["bounds"]

    normalized = {}
    for metric_name, value in metrics.items():
        normalized[metric_name] = normalize(value, bounds[metric_name]["min"], bounds[metric_name]["max"])

    ipkn = sum(normalized[k] * weights[k] for k in weights)

    thr = config["thresholds"]
    if ipkn <= thr["low"]:
        zone = "Приемлемая"
    elif ipkn <= thr["high"]:
        zone = "Умеренная"
    else:
        zone = "Высокая"

    return ipkn, zone, normalized
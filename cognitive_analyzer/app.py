import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import os
import tempfile
from pathlib import Path
from datetime import datetime

# Импорты из модулей core
from core.reader import read_file
from core.preprocessor import preprocess
from core.metrics import calculate_metrics
from core.aggregator import calculate_ipkn
from core.analyzer import analyze_document

# ─────────────────────────────────────────────────────────────
# 1. КОНФИГУРАЦИЯ И КЭШИРОВАНИЕ
# ─────────────────────────────────────────────────────────────
DEFAULT_CONFIG = {
    "weights": {"ASL": 0.35, "AWLS": 0.15, "TTR": 0.25, "H": 0.25},
    "bounds": {
        "ASL": {"min": 12.0, "max": 30.0},
        "AWLS": {"min": 1.8, "max": 3.2},
        "TTR": {"min": 0.25, "max": 0.75},
        "H": {"min": 3.5, "max": 8.5}
    },
    "thresholds": {"low": 0.3, "high": 0.6}
}


def load_config():
    path = Path("config.json")
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG


@st.cache_data(ttl=3600, show_spinner=False)
def analyze_file_cached(file_bytes, file_name, config):
    """Кэшируемая функция полного анализа файла."""
    suffix = Path(file_name).suffix.lower()
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        text, error = read_file(tmp_path)
        if error: return None, error, None

        sentences, words, lemmas = preprocess(text)
        if not words: return None, "Не удалось извлечь слова", None

        metrics, err = calculate_metrics(sentences, words, lemmas)
        if err: return None, err, None

        ipkn, zone, _ = calculate_ipkn(metrics, config)
        report = analyze_document(metrics, metrics | {"ИПКН": ipkn}, config)

        # Посентенцевый анализ для визуализации
        sent_data = []
        for sent in sentences:
            w = sent.split()
            if len(w) < 3: continue
            asl_loc = len(w)
            awls_loc = sum(1 for c in "".join(w).lower() if c in "аеёиоуыэюя") / len(w)
            ttr_loc = len(set(w)) / len(w)
            score = min(1.0, (asl_loc / 45) * 0.35 + (awls_loc / 4.5) * 0.15 + ttr_loc * 0.25 + 0.25)
            z = "Приемлемая" if score <= config["thresholds"]["low"] else "Умеренная" if score <= config["thresholds"][
                "high"] else "Высокая"
            sent_data.append({"text": sent, "score": round(score, 2), "zone": z})

        return {
            "name": file_name,
            "metrics": metrics,
            "ipkn": ipkn,
            "zone": zone,
            "report": report,
            "sentences": sent_data,
            "text": text[:2000] + "..." if len(text) > 2000 else text
        }, None, text
    finally:
        os.unlink(tmp_path)


# ─────────────────────────────────────────────────────────────
# 2. ИНТЕРФЕЙС И СТИЛИ
# ─────────────────────────────────────────────────────────────
st.set_page_config(page_title="Система оценки когнитивной нагрузки", page_icon="📊", layout="wide")

st.markdown("""
<style>
    .stApp { background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #e2e8f0; }
    .metric-card { background: linear-gradient(135deg, #1e293b, #334155); padding: 20px; border-radius: 16px; margin: 10px 0; border: 1px solid #475569; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1); transition: transform 0.2s; }
    .metric-card:hover { transform: translateY(-2px); }
    .success-box { background: linear-gradient(135deg, #064e3b, #065f46); border-left: 4px solid #10b981; padding: 15px; margin: 10px 0; border-radius: 8px; }
    .warning-box { background: linear-gradient(135deg, #451a03, #78350f); border-left: 4px solid #f59e0b; padding: 15px; margin: 10px 0; border-radius: 8px; }
    .danger-box { background: linear-gradient(135deg, #450a0a, #7f1d1d); border-left: 4px solid #ef4444; padding: 15px; margin: 10px 0; border-radius: 8px; }
    div[data-testid="stSidebar"] { background-color: #1e293b; border-right: 1px solid #334155; }
    .stDataFrame { background-color: #1e293b; border-radius: 12px; overflow: hidden; }
    .stButton>button { background: linear-gradient(135deg, #3b82f6, #6366f1); color: white; border: none; border-radius: 8px; padding: 10px 24px; font-weight: 600; transition: all 0.2s; }
    .stButton>button:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(59, 130, 246, 0.4); }
    h1, h2, h3 { color: #f8fafc; }
    .expander-header { font-weight: 600; font-size: 1.1em; color: #cbd5e1; }
    .stProgress > div > div { background: linear-gradient(90deg, #3b82f6, #6366f1); }
</style>
""", unsafe_allow_html=True)

st.title("📊 Система оценки когнитивной нагрузки")
st.caption("Автоматизированный анализ технической документации ТЭК")

config = load_config()

# ─────────────────────────────────────────────────────────────
# 3. БОКОВАЯ ПАНЕЛЬ
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("️ Настройки весов")

    w_asl = st.slider("📝 ASL (длина предложения)", 0.0, 1.0, config["weights"]["ASL"], 0.05)
    w_awls = st.slider("🔤 AWLS (длина слова)", 0.0, 1.0, config["weights"]["AWLS"], 0.05)
    w_ttr = st.slider("📚 TTR (лексика)", 0.0, 1.0, config["weights"]["TTR"], 0.05)
    w_h = st.slider("ℹ️ H (энтропия)", 0.0, 1.0, config["weights"]["H"], 0.05)

    total = w_asl + w_awls + w_ttr + w_h
    if abs(total - 1.0) > 0.01:
        st.warning(f"⚠️ Сумма весов: {total:.2f}. Рекомендуется 1.00")

    runtime_config = config.copy()
    runtime_config["weights"] = {"ASL": w_asl, "AWLS": w_awls, "TTR": w_ttr, "H": w_h}

    st.markdown("---")
    st.header("🎚️ Калибровка зон")
    with st.expander("📖 Как настроить распределение"):
        st.markdown("""
        Если все документы попадают в одну зону:
        1. **Сузьте границы нормализации** в `config.json` (раздел `bounds`)
        2. **Сдвиньте пороги** `thresholds.low` и `thresholds.high` ближе к медиане ваших данных
        3. **Загрузите контрастные документы**: короткую памятку vs длинный регламент
        """)

    t_low = st.slider("Нижний порог (Приемлемая/Умеренная)", 0.1, 0.5, config["thresholds"]["low"], 0.05)
    t_high = st.slider("Верхний порог (Умеренная/Высокая)", 0.5, 0.9, config["thresholds"]["high"], 0.05)
    if t_low >= t_high:
        st.error("⚠️ Нижний порог должен быть меньше верхнего")
    runtime_config["thresholds"] = {"low": t_low, "high": t_high}

    st.markdown("---")
    st.header(" Загрузка документов")

    uploaded_files = st.file_uploader(
        "Перетащите файлы или выберите",
        type=["txt", "docx", "pdf"],
        accept_multiple_files=True,
        help="Поддерживаются: TXT, DOCX, PDF"
    )

    analyze_button = st.button("🔍 Проанализировать", type="primary", use_container_width=True)

    st.markdown("---")
    st.info("💡 **Совет:** Для демонстрации загрузите 1 короткий документ и 1 сложный регламент")

    # История сессии
    if "history" not in st.session_state:
        st.session_state.history = []

    if st.session_state.history:
        st.markdown("📋 **История**")
        for item in st.session_state.history[-3:]:
            st.caption(f"{item['time']}: {item['docs']} док., ИПКН={item['avg_ipkn']}")

# ─────────────────────────────────────────────────────────────
# 4. ВКЛАДКИ ИНТЕРФЕЙСА
# ─────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📊 Анализ", "⚖️ Сравнение", "🔍 Предпросмотр", "📈 Аналитика"])

# ─── ВКЛАДКА 1: АНАЛИЗ ДОКУМЕНТА ───
with tab1:
    if uploaded_files:
        if analyze_button:
            results = []
            detailed_reports = {}
            progress_bar = st.progress(0)
            status_text = st.empty()

            for i, uploaded_file in enumerate(uploaded_files):
                status_text.text(f"Обработка ({i + 1}/{len(uploaded_files)}): {uploaded_file.name}")
                res, err, text = analyze_file_cached(uploaded_file.getvalue(), uploaded_file.name, runtime_config)

                if err:
                    st.error(f"❌ {uploaded_file.name}: {err}")
                else:
                    results.append(res)
                    detailed_reports[uploaded_file.name] = res["report"]
                progress_bar.progress((i + 1) / len(uploaded_files))

            status_text.text("✅ Анализ завершён!")

            if results:
                # === ДАННЫЕ ДЛЯ ОТОБРАЖЕНИЯ (чистые числа) ===
                df_display = pd.DataFrame([{
                    "Файл": r["name"],
                    "ASL": round(r["metrics"]["ASL"], 2),
                    "AWLS": round(r["metrics"]["AWLS"], 2),
                    "TTR": round(r["metrics"]["TTR"], 2),
                    "H": round(r["metrics"]["H"], 2),
                    "ИПКН": round(r["ipkn"], 2),
                    "Зона": r["zone"]
                } for r in results])

                # === ДАННЫЕ ДЛЯ ЭКСПОРТА В CSV (с префиксом ' для Excel) ===
                df_export = df_display.copy()
                for col in ["ASL", "AWLS", "TTR", "H", "ИПКН"]:
                    df_export[col] = df_export[col].apply(lambda x: f"'{x:.2f}")

                # === СТАТИСТИКА В КАРТОЧКАХ ===
                st.markdown("###  Общая статистика")
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.markdown(f'<div class="metric-card"><b> Документов</b><br>{len(df_display)}</div>',
                                unsafe_allow_html=True)
                with col2:
                    high_count = len(df_display[df_display["Зона"] == "Высокая"])
                    st.markdown(
                        f'<div class="metric-card"><b>🔴 Высокая нагрузка</b><br>{high_count} ({high_count / len(df_display) * 100:.0f}%)</div>',
                        unsafe_allow_html=True)
                with col3:
                    avg_ipkn = df_display["ИПКН"].mean()
                    st.markdown(f'<div class="metric-card"><b>📊 Средний ИПКН</b><br>{avg_ipkn:.2f}</div>',
                                unsafe_allow_html=True)
                with col4:
                    max_ipkn = df_display["ИПКН"].max()
                    st.markdown(f'<div class="metric-card"><b>🎯 Макс. ИПКН</b><br>{max_ipkn:.2f}</div>',
                                unsafe_allow_html=True)

                st.markdown("---")

                # === ТАБЛИЦА РЕЗУЛЬТАТОВ ===
                st.markdown("### 📋 Результаты анализа")
                st.dataframe(df_display, use_container_width=True, hide_index=True)

                # === ГРАФИКИ ===
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("###  Распределение ИПКН")
                    fig_bar = px.bar(
                        df_display, x="Файл", y="ИПКН", color="Зона",
                        color_discrete_map={"Приемлемая": "#10b981", "Умеренная": "#f59e0b", "Высокая": "#ef4444"},
                        title="Интегральный показатель когнитивной нагрузки"
                    )
                    fig_bar.update_layout(xaxis_tickangle=-45, height=350, plot_bgcolor="#1e293b",
                                          paper_bgcolor="#1e293b", font_color="#e2e8f0")
                    st.plotly_chart(fig_bar, use_container_width=True)

                with col2:
                    st.markdown("### 🎯 Профиль сложности")
                    if len(df_display) > 0:
                        metrics_avg = {
                            "ASL": df_display["ASL"].mean() / 50,
                            "TTR": df_display["TTR"].mean(),
                            "H": df_display["H"].mean() / 10
                        }
                        fig_radar = go.Figure(data=go.Scatterpolar(
                            r=[metrics_avg["ASL"], metrics_avg["TTR"], metrics_avg["H"]],
                            theta=["ASL", "TTR", "H"], fill='toself',
                            line_color='#3b82f6', fillcolor='rgba(59, 130, 246, 0.2)'
                        ))
                        fig_radar.update_layout(
                            polar=dict(radialaxis=dict(visible=True, range=[0, 1], gridcolor="#475569")),
                            height=350, plot_bgcolor="#1e293b", paper_bgcolor="#1e293b", font_color="#e2e8f0"
                        )
                        st.plotly_chart(fig_radar, use_container_width=True)

                st.markdown("---")

                # === ПОДРОБНЫЕ ОТЧЁТЫ ===
                st.markdown("### 📝 Подробный анализ")
                for r in results:
                    with st.expander(f"📄 {r['name']}", expanded=False):
                        verdict_color = {"Приемлемая": "success-box", "Умеренная": "warning-box",
                                         "Высокая": "danger-box"}.get(r["zone"], "warning-box")
                        st.markdown(
                            f'<div class="{verdict_color}"><b>Вердикт:</b> {r["report"]["overall_score"]}</div>',
                            unsafe_allow_html=True)

                        c1, c2 = st.columns(2)
                        with c1:
                            if r["report"]["strengths"]:
                                st.markdown("✅ **Сильные стороны:**")
                                for s in r["report"]["strengths"]:
                                    st.markdown(f"- {s}")
                        with c2:
                            if r["report"]["weaknesses"]:
                                st.markdown("️ **Проблемные области:**")
                                for w in r["report"]["weaknesses"]:
                                    st.markdown(f"- {w}")

                        if r["report"]["recommendations"]:
                            st.markdown("💡 **Рекомендации:**")
                            for i, rec in enumerate(r["report"]["recommendations"], 1):
                                st.markdown(f"{i}. {rec}")

                        st.markdown("🔍 **Детализация по метрикам:**")
                        for metric_name, metric_data in r["report"]["detailed_analysis"].items():
                            status_color = {"good": "success-box", "warning": "warning-box",
                                            "critical": "danger-box"}.get(metric_data["status"], "warning-box")
                            st.markdown(f"""
                            <div class="{status_color}">
                                <b>{metric_name}</b> — {metric_data['description']}<br>
                                Значение: <b>{metric_data['value']:.2f}</b> (оптимально: {metric_data['optimal']})<br>
                                <i>{metric_data['impact']}</i>
                            </div>
                            """, unsafe_allow_html=True)

                # === ЭКСПОРТ ===
                st.markdown("### 💾 Экспорт результатов")
                col1, col2 = st.columns(2)

                with col1:
                    csv = df_export.to_csv(index=False, sep=";", encoding="utf-8-sig")
                    st.download_button(
                        "📥 Скачать таблицу (CSV)",
                        csv,
                        f"analysis_{datetime.now().strftime('%Y%m%d')}.csv",
                        "text/csv",
                        use_container_width=True
                    )

                with col2:
                    json_report = json.dumps(detailed_reports, ensure_ascii=False, indent=2)
                    st.download_button(
                        "📥 Скачать подробный отчёт (JSON)",
                        json_report.encode("utf-8"),
                        f"detailed_{datetime.now().strftime('%Y%m%d')}.json",
                        "application/json",
                        use_container_width=True
                    )

                # Сохранение в историю
                st.session_state.history.append({
                    "time": datetime.now().strftime("%H:%M"),
                    "docs": len(results),
                    "avg_ipkn": round(df_display["ИПКН"].mean(), 2)
                })

    else:
        st.info(" Загрузите файлы в панели слева и нажмите «Проанализировать»")
        st.markdown("""
        ### 🎯 Возможности системы:
        - **📄 Поддержка форматов**: TXT, DOCX, PDF
        - **📊 4 метрики сложности**: ASL, AWLS, TTR, Энтропия
        - **📐Визуализация**: интерактивные графики и диаграммы
        - **💡 Рекомендации**: персональные советы по улучшению текста
        - **📝 Подробный отчёт**: анализ сильных и слабых сторон
        - **💾 Экспорт**: CSV (совместимый с Excel) и JSON
        """)

# ─── ВКЛАДКА 2: СРАВНЕНИЕ ВЕРСИЙ ───
with tab2:
    st.subheader("⚖️ Сравнение оригинала и отредактированной версии")
    col1, col2 = st.columns(2)
    with col1:
        orig = st.file_uploader(" Оригинал", type=["txt", "docx", "pdf"], key="orig")
    with col2:
        edited = st.file_uploader("️ Отредактированная", type=["txt", "docx", "pdf"], key="edited")

    if orig and edited and st.button("️ Сравнить", type="primary"):
        r1, e1, _ = analyze_file_cached(orig.getvalue(), orig.name, runtime_config)
        r2, e2, _ = analyze_file_cached(edited.getvalue(), edited.name, runtime_config)

        if not e1 and not e2:
            delta = {m: r2["metrics"][m] - r1["metrics"][m] for m in ["ASL", "AWLS", "TTR", "H"]}
            delta["ИПКН"] = r2["ipkn"] - r1["ipkn"]

            st.success(
                f"📉 Изменение ИПКН: {delta['ИПКН']:+.2f} ({(delta['ИПКН'] / r1['ipkn'] * 100 if r1['ipkn'] != 0 else 0):+.1f}%)")

            fig_comp = go.Figure(data=[
                go.Bar(name="Оригинал", x=list(delta.keys()),
                       y=[r1["metrics"].get(m, r1["ipkn"] if m == "ИПКН" else 0) for m in delta.keys()]),
                go.Bar(name="Редакция", x=list(delta.keys()),
                       y=[r2["metrics"].get(m, r2["ipkn"] if m == "ИПКН" else 0) for m in delta.keys()])
            ])
            fig_comp.update_layout(barmode='group', height=400, plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
                                   font_color="#e2e8f0")
            st.plotly_chart(fig_comp, use_container_width=True)

# ─── ВКЛАДКА 3: ПРЕДПРОСМОТР ТЕКСТА ───
with tab3:
    st.subheader("🔍 Предпросмотр текста с подсветкой")
    if uploaded_files and analyze_button and results:
        selected_file = st.selectbox("Выберите документ", [r["name"] for r in results])
        selected = next((r for r in results if r["name"] == selected_file), None)

        if selected and selected["sentences"]:
            st.markdown("### 🎨 Подсветка по уровню нагрузки")
            st.caption("Зелёный = приемлемо, Жёлтый = умеренно, Красный = высокая нагрузка")

            for s in selected["sentences"][:30]:
                color = {"Приемлемая": "#10b981", "Умеренная": "#f59e0b", "Высокая": "#ef4444"}[s["zone"]]
                st.markdown(f'''
                <div style="background:{color}22; padding:10px; margin:6px 0; border-left:4px solid {color}; border-radius:6px;">
                    <small style="color:{color}; font-weight:600;">ИПКН: {s["score"]}</small><br>
                    {s["text"]}
                </div>
                ''', unsafe_allow_html=True)

            if len(selected["sentences"]) > 30:
                st.caption(f"... и ещё {len(selected['sentences']) - 30} предложений")

# ─── ВКЛАДКА 4: АНАЛИТИКА ВЫБОРКИ ───
with tab4:
    st.subheader("📈 Аналитика по выборке")
    if uploaded_files and analyze_button and results:
        df_stats = pd.DataFrame([{
            "ASL": r["metrics"]["ASL"],
            "AWLS": r["metrics"]["AWLS"],
            "TTR": r["metrics"]["TTR"],
            "H": r["metrics"]["H"],
            "ИПКН": r["ipkn"]
        } for r in results])

        fig_hist = px.histogram(df_stats, x="ИПКН", nbins=10, title="Распределение ИПКН в выборке")
        fig_hist.update_layout(plot_bgcolor="#1e293b", paper_bgcolor="#1e293b", font_color="#e2e8f0")
        st.plotly_chart(fig_hist, use_container_width=True)

        if len(df_stats) >= 3:
            corr = df_stats.corr()
            fig_corr = px.imshow(corr, text_auto=".2f", title="Матрица корреляций метрик",
                                 color_continuous_scale="RdBu_r")
            fig_corr.update_layout(plot_bgcolor="#1e293b", paper_bgcolor="#1e293b", font_color="#e2e8f0")
            st.plotly_chart(fig_corr, use_container_width=True)
        else:
            st.info("ℹ️ Для построения матрицы корреляций нужно минимум 3 документа")

# ─────────────────────────────────────────────────────────────
# 5. ПОДВАЛ
# ─────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#64748b; font-size:0.85em;'>Система оценки когнитивной нагрузки технической документации ТЭК | Разработано для ВКР РГУ нефти и газа им. И.М. Губкина, 2026</div>",
    unsafe_allow_html=True)
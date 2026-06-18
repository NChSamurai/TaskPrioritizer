import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from ui.state import init_session_state
from ui.components.charts import (
    plot_priority_chart,
    plot_criteria_radar,
    plot_allocation_pie,
    plot_executor_load,
    plot_gantt_chart
)
from ui.components.utils import display_metrics

st.set_page_config(page_title="Дашборд", page_icon="📊")

init_session_state()

st.title("📊 Дашборд результатов")

if st.session_state.result is None:
    st.warning("Запустите приоритизацию на главной странице")
    st.stop()

result = st.session_state.result

if not result.success:
    st.error("Результаты содержат ошибки")
    for error in result.errors:
        st.error(error)
    st.stop()

# Ключевые метрики
display_metrics(result)

st.markdown("---")

# Графики
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Приоритеты", 
    "🎯 Радар", 
    "📊 Распределение", 
    "⏱️ Гант"
])

with tab1:
    st.subheader("Приоритеты задач")
    plot_priority_chart(result.priorities)
    
    # Таблица приоритетов
    if result.priorities:
        st.markdown("### Детальная таблица приоритетов")
        df = st.session_state.orchestrator.get_priority_matrix(
            st.session_state.tasks
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Радар критериев (Топ-5)")
    plot_criteria_radar(result.priorities)

with tab3:
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Распределение задач")
        plot_allocation_pie(result.allocation)
    
    with col2:
        st.subheader("Загрузка исполнителей")
        plot_executor_load(result.allocation)

with tab4:
    st.subheader("Диаграмма Ганта")
    plot_gantt_chart(result.allocation)

# Детали назначений
st.markdown("---")
st.subheader("📋 Детали назначений")

if result.allocation.assignments:
    for i, assignment in enumerate(result.allocation.assignments, 1):
        with st.expander(
            f"#{i} {assignment.task.description[:60]} → {assignment.executor.name}"
        ):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Задача:**")
                st.write(f"Описание: {assignment.task.description}")
                st.write(f"Часы: {assignment.task.estimated_hours}")
                st.write(f"Навыки: {', '.join(assignment.task.required_skills)}")
            with col2:
                st.markdown("**Исполнитель:**")
                st.write(f"Имя: {assignment.executor.name}")
                st.write(f"Навыки: {', '.join(assignment.executor.skills)}")
                st.write(f"Доступно: {assignment.executor.available_capacity}ч")

# Не назначенные задачи
if result.allocation.unassigned_tasks:
    st.markdown("---")
    st.subheader("⚠️ Неназначенные задачи")
    for task in result.allocation.unassigned_tasks:
        st.warning(
            f"**{task.description[:60]}** | "
            f"Часы: {task.estimated_hours} | "
            f"Навыки: {', '.join(task.required_skills)}"
        )
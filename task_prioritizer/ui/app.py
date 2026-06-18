"""
TaskPrioritizer - главная страница.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from ui.state import init_session_state, clear_all
from src.data.generator import DemoDataGenerator

# Конфигурация страницы
st.set_page_config(
    page_title="TaskPrioritizer",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Инициализация
init_session_state()

# Заголовок
st.title("TaskPrioritizer")
st.markdown("### Система приоритизации и распределения задач")
st.markdown("---")

# Боковая панель
with st.sidebar:
    st.header("Настройки")
    
    # Метод скоринга
    scoring_method = st.selectbox(
        "Метод приоритизации",
        options=['topsis', 'wsm'],
        index=0,
        help="TOPSIS - более точный, WSM - более простой"
    )
    
    # Веса критериев
    st.subheader("Веса критериев")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        w_urgency = st.slider("Срочность", 0.0, 1.0, 0.4, 0.05)
    with col2:
        w_complexity = st.slider("Сложность", 0.0, 1.0, 0.2, 0.05)
    with col3:
        w_value = st.slider("Ценность", 0.0, 1.0, 0.4, 0.05)
    
    total_w = w_urgency + w_complexity + w_value
    st.caption(f"Сумма весов: {total_w:.2f} {'✅' if abs(total_w - 1.0) < 0.01 else '⚠️ Сумма должна быть 1.0'}")
    
    # Настройки солвера
    st.subheader("Настройки распределения")
    allow_partial = st.checkbox("Разрешить частичное назначение", value=True)
    prioritize_skills = st.checkbox("Приоритет навыков", value=True)
    time_limit = st.slider("Лимит времени (сек)", 10, 120, 60, 10)
    
    st.markdown("---")
    
    # Демо-данные
    st.subheader("🎲 Демо-данные")
    
    demo_col1, demo_col2 = st.columns(2)
    
    with demo_col2:
        if st.button("Realistic", use_container_width=True, type="primary"):
            tasks, executors = DemoDataGenerator.get_realistic_scenario()
            clear_all()
            st.session_state.tasks = tasks
            st.session_state.executors = executors
            st.rerun()
        
        if st.button("Случайные", use_container_width=True):
            tasks = DemoDataGenerator.generate_tasks(8)
            executors = DemoDataGenerator.generate_executors(4)
            clear_all()
            st.session_state.tasks = tasks
            st.session_state.executors = executors
            st.rerun()
    
    st.markdown("---")
    
    # Кнопка очистки
    if st.button("Очистить все данные", use_container_width=True):
        clear_all()
        st.rerun()

# Основной контент
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Задач", len(st.session_state.tasks))
with col2:
    st.metric("Исполнителей", len(st.session_state.executors))
with col3:
    has_result = st.session_state.result is not None
    st.metric(
        "Готовность", 
        "✅ Готово" if len(st.session_state.tasks) >= 2 and len(st.session_state.executors) >= 1 else "⚠️ Не готово"
    )

st.markdown("---")

# Текущие данные
if st.session_state.tasks or st.session_state.executors:
    with st.expander("Текущие данные", expanded=not st.session_state.result):
        tab1, tab2 = st.tabs(["Задачи", "Исполнители"])
        
        with tab1:
            if st.session_state.tasks:
                from ui.components.utils import display_tasks_table
                display_tasks_table(st.session_state.tasks)
            else:
                st.info("Нет задач")
        
        with tab2:
            if st.session_state.executors:
                from ui.components.utils import display_executors_table
                display_executors_table(st.session_state.executors)
            else:
                st.info("Нет исполнителей")

st.markdown("---")

# Быстрый запуск
if st.button("Запустить приоритизацию и распределение", type="primary", use_container_width=True):
    if len(st.session_state.tasks) < 2:
        st.error("Добавьте минимум 2 задачи")
    elif len(st.session_state.executors) < 1:
        st.error("Добавьте минимум 1 исполнителя")
    elif abs(total_w - 1.0) > 0.01:
        st.error("Сумма весов должна быть равна 1.0")
    else:
        # Обновляем настройки оркестратора
        weights = {
            'urgency': w_urgency,
            'complexity': w_complexity,
            'value': w_value
        }
        st.session_state.orchestrator.update_weights(weights)
        st.session_state.orchestrator.scoring_method = scoring_method
        st.session_state.orchestrator.allow_partial_assignment = allow_partial
        st.session_state.orchestrator.prioritize_skills = prioritize_skills
        st.session_state.orchestrator.solver_time_limit = time_limit
        
        from ui.state import run_pipeline
        with st.spinner("Выполняется оптимизация..."):
            result = run_pipeline()
            if result and result.success:
                st.success("✅ Распределение выполнено успешно!")
                st.balloons()
                st.rerun()
            else:
                st.error("❌ Ошибка при выполнении")
                if result:
                    for error in result.errors:
                        st.error(error)

st.markdown("---")
st.caption(" Используйте кнопки 'Демо-данные' в боковой панели для быстрой загрузки тестовых данных")
st.caption("Перейдите на вкладки 'Задачи' и 'Исполнители' для ручного добавления")
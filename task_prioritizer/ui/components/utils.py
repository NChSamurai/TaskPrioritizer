"""
Утилиты для UI.
"""
import streamlit as st
import pandas as pd
from typing import List
from src.models.task import Task
from src.models.executor import Executor


def display_tasks_table(tasks: List[Task]):
    """Отображение таблицы задач."""
    if not tasks:
        st.info("Нет добавленных задач")
        return
    
    df = pd.DataFrame([
        {
            'ID': str(t.id)[:8],
            'Описание': t.description[:60],
            'Срочность': t.urgency,
            'Сложность': t.complexity,
            'Ценность': t.value,
            'Часы': t.estimated_hours,
            'Навыки': ', '.join(t.required_skills),
            'Статус': t.status.value
        }
        for t in tasks
    ])
    
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            'ID': st.column_config.TextColumn('ID', width='small'),
            'Описание': st.column_config.TextColumn('Описание', width='medium'),
        }
    )


def display_executors_table(executors: List[Executor]):
    """Отображение таблицы исполнителей."""
    if not executors:
        st.info("Нет добавленных исполнителей")
        return
    
    df = pd.DataFrame([
        {
            'ID': str(e.id)[:8],
            'Имя': e.name,
            'Доступно часов': e.available_capacity,
            'Всего часов': e.capacity,
            'Навыки': ', '.join(e.skills),
            'Макс. задач': e.max_tasks or 'Без ограничений'
        }
        for e in executors
    ])
    
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


def display_metrics(result):
    """Отображение метрик."""
    if not result or not result.success:
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Всего задач",
            result.metadata.get('total_tasks', 0)
        )
    
    with col2:
        st.metric(
            "Назначено",
            result.metadata.get('assigned_tasks', 0)
        )
    
    with col3:
        st.metric(
            "Процент назначения",
            f"{result.metadata.get('assignment_rate', 0):.1f}%"
        )
    
    with col4:
        st.metric(
            "Средняя загрузка",
            f"{result.metadata.get('avg_executor_utilization', 0):.1f}%"
        )
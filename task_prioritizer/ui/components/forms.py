"""
Формы для ввода данных.
"""
import streamlit as st
from src.models.task import Task
from src.models.executor import Executor
from ui.state import add_task, add_executor


def task_input_form():
    """Форма добавления задачи."""
    with st.form("task_form", clear_on_submit=True):
        st.subheader("📝 Новая задача")
        
        description = st.text_input(
            "Описание задачи",
            placeholder="Например: Добавить систему аутентификации"
        )
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            urgency = st.slider(
                "Срочность",
                min_value=0.0,
                max_value=10.0,
                value=5.0,
                step=0.5,
                help="Насколько срочно нужно выполнить задачу (0-10)"
            )
        
        with col2:
            complexity = st.slider(
                "Сложность",
                min_value=0.0,
                max_value=10.0,
                value=5.0,
                step=0.5,
                help="Насколько сложная задача (0-10)"
            )
        
        with col3:
            value = st.slider(
                "Бизнес-ценность",
                min_value=0.0,
                max_value=10.0,
                value=5.0,
                step=0.5,
                help="Ценность для бизнеса (0-10)"
            )
        
        col4, col5 = st.columns(2)
        
        with col4:
            estimated_hours = st.number_input(
                "Оценка часов",
                min_value=0.5,
                max_value=1000.0,
                value=10.0,
                step=0.5
            )
        
        with col5:
            skills_input = st.text_input(
                "Требуемые навыки (через запятую)",
                placeholder="python, api, database"
            )
        
        submitted = st.form_submit_button("✅ Добавить задачу")
        
        if submitted:
            if not description:
                st.error("Введите описание задачи")
                return
            
            skills = [
                s.strip().lower() 
                for s in skills_input.split(",") 
                if s.strip()
            ]
            
            task = Task(
                description=description,
                urgency=urgency,
                complexity=complexity,
                value=value,
                estimated_hours=estimated_hours,
                required_skills=skills
            )
            
            add_task(task)
            st.success(f"Задача '{description[:50]}' добавлена!")


def executor_input_form():
    """Форма добавления исполнителя."""
    with st.form("executor_form", clear_on_submit=True):
        st.subheader("👤 Новый исполнитель")
        
        name = st.text_input(
            "Имя исполнителя",
            placeholder="Например: Анна Петрова"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            capacity = st.number_input(
                "Доступные часы в неделю",
                min_value=1.0,
                max_value=168.0,
                value=40.0,
                step=1.0
            )
        
        with col2:
            current_load = st.number_input(
                "Текущая загрузка (часы)",
                min_value=0.0,
                max_value=capacity,
                value=0.0,
                step=1.0
            )
        
        skills_input = st.text_input(
            "Навыки (через запятую)",
            placeholder="python, javascript, docker"
        )
        
        max_tasks = st.number_input(
            "Макс. количество задач (0 = без ограничений)",
            min_value=0,
            value=0,
            step=1
        )
        
        submitted = st.form_submit_button("✅ Добавить исполнителя")
        
        if submitted:
            if not name:
                st.error("Введите имя исполнителя")
                return
            
            skills = [
                s.strip().lower() 
                for s in skills_input.split(",") 
                if s.strip()
            ]
            
            executor = Executor(
                name=name,
                capacity=capacity,
                current_load=current_load,
                skills=skills,
                max_tasks=None if max_tasks == 0 else max_tasks
            )
            
            add_executor(executor)
            st.success(f"Исполнитель '{name}' добавлен!")
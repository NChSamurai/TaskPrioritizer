"""
Управление состоянием Streamlit приложения.
"""
import streamlit as st
from typing import List
from src.models.task import Task
from src.models.executor import Executor
from src.pipeline.orchestrator import TaskPrioritizerOrchestrator, PipelineResult


def init_session_state():
    """Инициализация session_state."""
    if 'tasks' not in st.session_state:
        st.session_state.tasks = []
    
    if 'executors' not in st.session_state:
        st.session_state.executors = []
    
    if 'result' not in st.session_state:
        st.session_state.result = None
    
    if 'orchestrator' not in st.session_state:
        st.session_state.orchestrator = TaskPrioritizerOrchestrator()


def add_task(task: Task):
    """Добавление задачи."""
    st.session_state.tasks.append(task)


def add_executor(executor: Executor):
    """Добавление исполнителя."""
    st.session_state.executors.append(executor)


def remove_task(task_id: str):
    """Удаление задачи."""
    st.session_state.tasks = [
        t for t in st.session_state.tasks if str(t.id) != task_id
    ]


def remove_executor(executor_id: str):
    """Удаление исполнителя."""
    st.session_state.executors = [
        e for e in st.session_state.executors if str(e.id) != executor_id
    ]


def run_pipeline() -> PipelineResult:
    """Запуск пайплайна."""
    if not st.session_state.tasks or not st.session_state.executors:
        st.warning("Добавьте задачи и исполнителей перед запуском")
        return None
    
    result = st.session_state.orchestrator.run(
        st.session_state.tasks,
        st.session_state.executors
    )
    st.session_state.result = result
    return result


def clear_all():
    """Очистка всех данных."""
    st.session_state.tasks = []
    st.session_state.executors = []
    st.session_state.result = None
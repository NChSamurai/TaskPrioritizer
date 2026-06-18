"""
Фикстуры для тестов TaskPrioritizer.
"""
import sys
from pathlib import Path
import pytest
from uuid import UUID

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.task import Task, TaskPriority, TaskStatus
from src.models.executor import Executor, ExecutorLoad
from src.models.allocation import Allocation, TaskAssignment


@pytest.fixture
def sample_task():
    """Одна тестовая задача."""
    return Task(
        id=UUID("123e4567-e89b-12d3-a456-426614174000"),
        description="Добавить систему аутентификации",
        urgency=8.5,
        complexity=6.0,
        value=9.0,
        required_skills=["python", "auth"],
        estimated_hours=20.0,
        status=TaskStatus.NEW
    )


@pytest.fixture
def sample_tasks():
    """Набор тестовых задач."""
    return [
        Task(
            id=UUID("123e4567-e89b-12d3-a456-426614174000"),
            description="Система аутентификации",
            urgency=8.5,
            complexity=6.0,
            value=9.0,
            required_skills=["python", "auth"],
            estimated_hours=20.0
        ),
        Task(
            id=UUID("123e4567-e89b-12d3-a456-426614174001"),
            description="API для отчётов",
            urgency=5.0,
            complexity=4.0,
            value=7.0,
            required_skills=["python", "api"],
            estimated_hours=15.0
        ),
        Task(
            id=UUID("123e4567-e89b-12d3-a456-426614174002"),
            description="Рефакторинг базы данных",
            urgency=3.0,
            complexity=9.0,
            value=8.0,
            required_skills=["database", "sql"],
            estimated_hours=30.0
        ),
        Task(
            id=UUID("123e4567-e89b-12d3-a456-426614174003"),
            description="Деплой в production",
            urgency=10.0,
            complexity=3.0,
            value=10.0,
            required_skills=["devops", "docker"],
            estimated_hours=5.0
        ),
        Task(
            id=UUID("123e4567-e89b-12d3-a456-426614174004"),
            description="UI для админки",
            urgency=2.0,
            complexity=5.0,
            value=4.0,
            required_skills=["frontend", "react"],
            estimated_hours=25.0
        )
    ]


@pytest.fixture
def sample_executor():
    """Один тестовый исполнитель."""
    return Executor(
        id=UUID("223e4567-e89b-12d3-a456-426614174001"),
        name="Анна Петрова",
        capacity=40.0,
        skills=["python", "auth", "api"],
        current_load=10.0,
        max_tasks=3
    )


@pytest.fixture
def sample_executors():
    """Набор тестовых исполнителей."""
    return [
        Executor(
            id=UUID("223e4567-e89b-12d3-a456-426614174001"),
            name="Анна Петрова",
            capacity=40.0,
            skills=["python", "auth", "api"],
            current_load=10.0,
            max_tasks=3
        ),
        Executor(
            id=UUID("223e4567-e89b-12d3-a456-426614174002"),
            name="Иван Сидоров",
            capacity=35.0,
            skills=["database", "sql", "python"],
            current_load=5.0,
            max_tasks=4
        ),
        Executor(
            id=UUID("223e4567-e89b-12d3-a456-426614174003"),
            name="Мария Иванова",
            capacity=30.0,
            skills=["devops", "docker", "python"],
            current_load=20.0,
            max_tasks=2
        ),
        Executor(
            id=UUID("223e4567-e89b-12d3-a456-426614174004"),
            name="Пётр Смирнов",
            capacity=40.0,
            skills=["frontend", "react", "ui"],
            current_load=0.0,
            max_tasks=5
        )
    ]


@pytest.fixture
def sample_task_priority(sample_task):
    """Приоритизированная задача."""
    return TaskPriority(
        task=sample_task,
        score=7.83,
        rank=1,
        urgency_score=8.5,
        complexity_score=6.0,
        value_score=9.0
    )


@pytest.fixture
def sample_allocation(sample_task, sample_executor):
    """Пример распределения."""
    assignment = TaskAssignment(
        task=sample_task,
        executor=sample_executor
    )
    
    executor_load = ExecutorLoad(
        executor=sample_executor,
        assigned_hours=20.0,
        task_count=1,
        utilization=50.0
    )
    
    return Allocation(
        id=UUID("323e4567-e89b-12d3-a456-426614174005"),
        assignments=[assignment],
        unassigned_tasks=[],
        executor_loads=[executor_load],
        total_score=7.83
    )


@pytest.fixture
def empty_allocation():
    """Пустое распределение."""
    return Allocation(
        assignments=[],
        unassigned_tasks=[],
        executor_loads=[],
        total_score=0.0
    )
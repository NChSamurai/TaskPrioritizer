"""
Юнит-тесты для моделей.
"""
import pytest
from pydantic import ValidationError

from src.models.task import Task, TaskPriority, TaskStatus
from src.models.executor import Executor, ExecutorLoad
from src.models.allocation import Allocation, TaskAssignment


class TestTask:
    """Тесты модели Task."""
    
    def test_create_valid_task(self):
        """Создание валидной задачи."""
        task = Task(
            description="Тестовая задача",
            urgency=5.0,
            complexity=5.0,
            value=5.0,
            estimated_hours=10.0,
            required_skills=["python", "testing"]
        )
        assert task.urgency == 5.0
        assert task.status == TaskStatus.NEW
        assert len(task.required_skills) == 2
    
    def test_urgency_out_of_range(self):
        """Срочность вне диапазона."""
        with pytest.raises(ValidationError):
            Task(
                description="Задача",
                urgency=15.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=10.0
            )
    
    def test_empty_description(self):
        """Пустое описание задачи."""
        with pytest.raises(ValidationError):
            Task(
                description="",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=10.0
            )
    
    def test_criteria_vector(self, sample_task):
        """Проверка вектора критериев."""
        vector = sample_task.criteria_vector
        assert vector == [8.5, 6.0, 9.0]
        assert len(vector) == 3
    
    def test_skills_normalization(self):
        """Нормализация навыков (lowercase, strip)."""
        task = Task(
            description="Задача",
            urgency=5.0,
            complexity=5.0,
            value=5.0,
            estimated_hours=10.0,
            required_skills=["  Python  ", "API"]
        )
        assert task.required_skills == ["python", "api"]
    
    def test_empty_skill_string(self):
        """Пустая строка в навыках."""
        with pytest.raises(ValidationError):
            Task(
                description="Задача",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=10.0,
                required_skills=["python", "   "]
            )


class TestExecutor:
    """Тесты модели Executor."""
    
    def test_create_valid_executor(self):
        """Создание валидного исполнителя."""
        executor = Executor(
            name="Тестовый исполнитель",
            capacity=40.0,
            skills=["python", "testing"]
        )
        assert executor.available_capacity == 40.0
        assert executor.is_available
    
    def test_load_exceeds_capacity(self):
        """Загрузка превышает ёмкость."""
        with pytest.raises(ValidationError):
            Executor(
                name="Перегружен",
                capacity=40.0,
                current_load=50.0
            )
    
    def test_available_capacity(self):
        """Проверка доступной ёмкости."""
        executor = Executor(
            name="Занятой",
            capacity=40.0,
            current_load=35.0
        )
        assert executor.available_capacity == 5.0
        assert executor.is_available
    
    def test_fully_loaded(self):
        """Полностью загруженный исполнитель."""
        executor = Executor(
            name="Занятой",
            capacity=40.0,
            current_load=40.0
        )
        assert executor.available_capacity == 0
        assert not executor.is_available


class TestAllocation:
    """Тесты модели Allocation."""
    
    def test_empty_allocation(self, empty_allocation):
        """Пустое распределение."""
        assert empty_allocation.assignment_count == 0
        assert empty_allocation.unassigned_count == 0
        assert empty_allocation.total_score == 0.0
    
    def test_allocation_with_assignments(self, sample_allocation):
        """Распределение с назначениями."""
        assert sample_allocation.assignment_count == 1
        assert sample_allocation.unassigned_count == 0
        assert sample_allocation.total_score > 0
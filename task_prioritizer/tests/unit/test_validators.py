"""
Юнит-тесты для бизнес-валидаторов.
"""
import pytest
from uuid import UUID

from src.models.task import Task, TaskStatus
from src.models.executor import Executor
from src.prioritization.validator import (
    PrioritizationValidator,
    PrioritizationValidationError
)
from src.allocation.validator import (
    AllocationValidator,
    AllocationValidationError
)


class TestPrioritizationValidator:
    """Тесты валидатора приоритизации."""
    
    @pytest.fixture
    def validator(self):
        return PrioritizationValidator()
    
    def test_valid_tasks(self, validator, sample_tasks):
        """Валидация корректного списка задач."""
        validator.validate(sample_tasks)  # Не должно вызывать ошибок
    
    def test_empty_list(self, validator):
        """Пустой список задач."""
        with pytest.raises(PrioritizationValidationError, match="не может быть пустым"):
            validator.validate([])
    
    def test_single_task(self, validator, sample_task):
        """Одна задача (меньше минимума)."""
        with pytest.raises(PrioritizationValidationError, match="Недостаточно задач"):
            validator.validate([sample_task])
    
    def test_duplicate_ids(self, validator, sample_task):
        """Дубликаты ID задач."""
        task2 = sample_task.model_copy()
        with pytest.raises(PrioritizationValidationError, match="дубликаты"):
            validator.validate([sample_task, task2])
    
    def test_identical_criteria(self, validator):
        """Все задачи с одинаковыми критериями."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Задача {i}",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=10.0
            )
            for i in range(5)
        ]
        with pytest.raises(PrioritizationValidationError, match="одинаковое значение"):
            validator.validate(tasks)
    
    def test_task_with_zero_criteria(self, validator):
        """Задача с нулевыми критериями."""
        task = Task(
            description="Нулевая задача",
            urgency=0,
            complexity=0,
            value=0,
            estimated_hours=10.0
        )
        with pytest.raises(PrioritizationValidationError, match="нулевые значения"):
            validator.validate_task_solo(task)


class TestAllocationValidator:
    """Тесты валидатора распределения."""
    
    @pytest.fixture
    def validator(self):
        return AllocationValidator()
    
    def test_valid_allocation(self, validator, sample_tasks, sample_executors):
        """Валидация корректных данных для распределения."""
        validator.validate(sample_tasks, sample_executors)
    
    def test_empty_executors(self, validator, sample_tasks):
        """Пустой список исполнителей."""
        with pytest.raises(AllocationValidationError, match="не может быть пустым"):
            validator.validate(sample_tasks, [])
    
    def test_empty_tasks(self, validator, sample_executors):
        """Пустой список задач."""
        with pytest.raises(AllocationValidationError, match="не может быть пустым"):
            validator.validate([], sample_executors)
    
    def test_insufficient_capacity(self, validator):
        """Недостаточно общей ёмкости."""
        tasks = [
            Task(
                description=f"Большая задача {i}",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=100.0  # Очень много часов
            )
            for i in range(10)
        ]
        
        executors = [
            Executor(
                name="Один исполнитель",
                capacity=40.0,
                skills=["general"]
            )
        ]
        
        with pytest.raises(AllocationValidationError, match="Недостаточно ресурсов"):
            validator.validate(tasks, executors)
    
    def test_missing_skills(self, validator):
        """Нет исполнителей с нужными навыками."""
        tasks = [
            Task(
                description="Специализированная задача",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=10.0,
                required_skills=["rust", "blockchain"]  # Редкие навыки
            )
        ]
        
        executors = [
            Executor(
                name="Обычный разработчик",
                capacity=40.0,
                skills=["python", "javascript"]
            )
        ]
        
        # Проверяем, что сообщение содержит ключевую фразу
        with pytest.raises(AllocationValidationError, match="Нет исполнителей с требуемыми навыками"):
            validator.validate(tasks, executors)
    
    def test_executor_without_skills(self, validator, sample_tasks):
        """Исполнитель без указанных навыков."""
        executors = [
            Executor(
                name="Без навыков",
                capacity=40.0,
                skills=[]  # Пустые навыки
            )
        ]
        
        # Теперь эта проверка сработает первой (до проверки ёмкости)
        with pytest.raises(AllocationValidationError, match="не указаны навыки"):
            validator.validate(sample_tasks, executors)
    
    def test_task_too_large(self, validator):
        """Задача больше максимальной доступной ёмкости."""
        tasks = [
            Task(
                description="Огромная задача",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=45.0  # Больше, чем у любого исполнителя
            )
        ]
        
        # Добавляем 2 исполнителя чтобы пройти проверку общей ёмкости
        executors = [
            Executor(
                name="Разработчик 1",
                capacity=40.0,
                skills=["python"]
            ),
            Executor(
                name="Разработчик 2",
                capacity=40.0,
                skills=["python"]
            )
        ]
        
        with pytest.raises(AllocationValidationError, match="превышают максимальную"):
            validator.validate(tasks, executors)
    
    def test_valid_assignment(self, validator, sample_task, sample_executor):
        """Валидация конкретного назначения."""
        validator.validate_assignment(sample_task, sample_executor)
    
    def test_assignment_wrong_skills(self, validator):
        """Назначение при несовпадении навыков."""
        task = Task(
            description="DevOps задача",
            urgency=5.0,
            complexity=5.0,
            value=5.0,
            estimated_hours=10.0,
            required_skills=["kubernetes", "terraform"]
        )
        
        executor = Executor(
            name="Python разработчик",
            capacity=40.0,
            skills=["python", "django"]
        )
        
        with pytest.raises(AllocationValidationError, match="не имеет навыков"):
            validator.validate_assignment(task, executor)
    
    def test_assignment_exceeds_capacity(self, validator):
        """Назначение при превышении ёмкости."""
        task = Task(
            description="Большая задача",
            urgency=5.0,
            complexity=5.0,
            value=5.0,
            estimated_hours=35.0
        )
        
        executor = Executor(
            name="Занятой разработчик",
            capacity=40.0,
            current_load=30.0,  # Доступно только 10 часов
            skills=["python"]
        )
        
        with pytest.raises(AllocationValidationError, match="Недостаточно ёмкости"):
            validator.validate_assignment(task, executor)
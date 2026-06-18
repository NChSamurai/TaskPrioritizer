"""
Юнит-тесты для оркестратора.
"""
import pytest
from uuid import UUID

from src.models.task import Task, TaskStatus
from src.models.executor import Executor
from src.pipeline.orchestrator import (
    TaskPrioritizerOrchestrator,
    TaskPrioritizerFacade,
    TaskPrioritizerError,
    PipelineResult,
)


class TestPipelineResult:
    """Тесты PipelineResult."""
    
    def test_success_result(self):
        """Успешный результат."""
        result = PipelineResult(success=True)
        assert result.success
        assert result.is_empty
    
    def test_failure_result(self):
        """Результат с ошибкой."""
        result = PipelineResult(
            success=False,
            errors=["Ошибка валидации"]
        )
        assert not result.success
        assert len(result.errors) == 1
    
    def test_to_dict(self):
        """Сериализация в словарь."""
        result = PipelineResult(
            success=True,
            warnings=["Предупреждение"],
            metadata={'total_tasks': 10}
        )
        d = result.to_dict()
        assert d['success'] == True
        assert 'total_tasks' in d['metadata']
        assert 'timestamp' in d


class TestTaskPrioritizerOrchestrator:
    """Тесты оркестратора."""
    
    @pytest.fixture
    def orchestrator(self):
        """Оркестратор с настройками по умолчанию."""
        return TaskPrioritizerOrchestrator()
    
    @pytest.fixture
    def strict_orchestrator(self):
        """Строгий оркестратор."""
        return TaskPrioritizerOrchestrator(strict_validation=True)
    
    def test_full_pipeline(self, orchestrator, sample_tasks, sample_executors):
        """Полный пайплайн."""
        result = orchestrator.run(sample_tasks, sample_executors)
        
        assert result.success
        assert len(result.priorities) > 0
        assert result.allocation is not None
        assert result.allocation.assignment_count > 0
        assert len(result.errors) == 0
    
    def test_validate_only(self, orchestrator, sample_tasks, sample_executors):
        """Только валидация и приоритизация."""
        result = orchestrator.run(
            sample_tasks,
            sample_executors,
            validate_only=True
        )
        
        assert result.success
        assert len(result.priorities) > 0
        assert result.allocation is None
    
    def test_empty_tasks(self, orchestrator, sample_executors):
        """Пустой список задач."""
        result = orchestrator.run([], sample_executors)
        
        assert not result.success
        assert len(result.errors) > 0
    
    def test_empty_executors(self, orchestrator, sample_tasks):
        """Пустой список исполнителей."""
        result = orchestrator.run(sample_tasks, [])
        
        assert not result.success
        assert len(result.errors) > 0
    
    def test_step_by_step(self, orchestrator, sample_tasks, sample_executors):
        """Пошаговое выполнение."""
        priority_result, full_result = orchestrator.run_step_by_step(
            sample_tasks,
            sample_executors
        )
        
        assert priority_result.success
        assert len(priority_result.priorities) > 0
        assert priority_result.allocation is None
        
        assert full_result.success
        assert full_result.allocation is not None
    
    def test_add_task(self, orchestrator, sample_tasks, sample_executors):
        """Добавление новой задачи."""
        new_task = Task(
            description="Новая срочная задача",
            urgency=10.0,
            complexity=3.0,
            value=9.0,
            estimated_hours=10.0,
            required_skills=["python"]
        )
        
        result = orchestrator.add_task_and_reprioritize(
            new_task,
            sample_tasks,
            sample_executors
        )
        
        assert result.success
        # Новая задача должна быть в приоритетах
        task_ids = [str(p.task.id) for p in result.priorities]
        assert str(new_task.id) in task_ids
    
    def test_remove_task(self, orchestrator, sample_tasks, sample_executors):
        """Удаление задачи."""
        task_to_remove = sample_tasks[0]
        original_count = len(sample_tasks)
        
        result = orchestrator.remove_task_and_reprioritize(
            str(task_to_remove.id),
            sample_tasks,
            sample_executors
        )
        
        assert result.success
        assert len(result.priorities) == original_count - 1
    
    def test_remove_nonexistent_task(self, orchestrator, sample_tasks, sample_executors):
        """Удаление несуществующей задачи."""
        result = orchestrator.remove_task_and_reprioritize(
            "nonexistent-id",
            sample_tasks,
            sample_executors
        )
        
        assert not result.success
        assert len(result.errors) > 0
    
    def test_update_weights(self, orchestrator, sample_tasks, sample_executors):
        """Обновление весов."""
        new_weights = {
            'urgency': 0.5,
            'complexity': 0.3,
            'value': 0.2,
        }
        orchestrator.update_weights(new_weights)
        
        result = orchestrator.run(sample_tasks, sample_executors)
        assert result.success
    
    def test_priority_matrix(self, orchestrator, sample_tasks):
        """Получение матрицы приоритетов."""
        df = orchestrator.get_priority_matrix(sample_tasks)
        
        assert len(df) == len(sample_tasks)
        assert 'Ранг' in df.columns
        assert 'Общий Score' in df.columns
    

class TestTaskPrioritizerFacade:
    """Тесты фасада."""
    
    @pytest.fixture
    def facade(self):
        """Фасад."""
        return TaskPrioritizerFacade()
    
    def test_process(self, facade, sample_tasks, sample_executors):
        """Базовый процесс."""
        result = facade.process(sample_tasks, sample_executors)
        assert result.success
    
    def test_process_with_weights(self, facade, sample_tasks, sample_executors):
        """Процесс с кастомными весами."""
        result = facade.process_with_custom_weights(
            sample_tasks,
            sample_executors,
            urgency_weight=0.6,
            complexity_weight=0.2,
            value_weight=0.2
        )
        assert result.success
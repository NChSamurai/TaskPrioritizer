"""
Интеграционные тесты полного пайплайна.
"""
import pytest

from src.pipeline.orchestrator import TaskPrioritizerOrchestrator
from src.models.task import Task
from src.models.executor import Executor


class TestIntegrationPipeline:
    """Интеграционные тесты."""
    
    @pytest.fixture
    def orchestrator(self):
        """Оркестратор."""
        return TaskPrioritizerOrchestrator(
            scoring_method='topsis',
            allow_partial_assignment=True,
            prioritize_skills=True
        )
    
    def test_real_world_scenario(self, orchestrator, sample_tasks, sample_executors):
        """Реальный сценарий использования."""
        # Запускаем пайплайн
        result = orchestrator.run(sample_tasks, sample_executors)
        
        # Проверяем успешность
        assert result.success
        assert len(result.errors) == 0
        
        # Проверяем приоритеты
        priorities = result.priorities
        assert len(priorities) == len(sample_tasks)
        
        # Самый высокий приоритет у задачи с максимальной срочностью
        # (в нашем случае "Деплой в production" с urgency=10.0)
        top_task = priorities[0].task
        assert top_task.description == "Деплой в production"
        
        # Проверяем распределение
        allocation = result.allocation
        assert allocation is not None
        
        # Проверяем, что все назначения валидны
        for assignment in allocation.assignments:
            # Навыки соответствуют
            if assignment.task.required_skills:
                for skill in assignment.task.required_skills:
                    assert skill in assignment.executor.skills
            
            # Часы не превышают ёмкость
            assert assignment.task.estimated_hours <= assignment.executor.available_capacity
        
        # Проверяем загрузку исполнителей
        for load in allocation.executor_loads:
            assert 0 <= load.utilization <= 100
            assert load.assigned_hours >= 0
    

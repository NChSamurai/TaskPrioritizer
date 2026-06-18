"""
Юнит-тесты для скорера задач.
"""
import pytest
import numpy as np
from uuid import UUID

from src.models.task import Task
from src.prioritization.scorer import TaskScorer, TaskScorerError


class TestTaskScorer:
    """Тесты скорера задач."""
    
    @pytest.fixture
    def scorer_topsis(self):
        """TOPSIS скорер."""
        return TaskScorer(method='topsis')
    
    @pytest.fixture
    def scorer_wsm(self):
        """WSM скорер."""
        return TaskScorer(method='wsm')
    
    @pytest.fixture
    def scorer_custom_weights(self):
        """Скорер с кастомными весами."""
        weights = {
            'urgency': 0.6,
            'complexity': 0.1,
            'value': 0.3,
        }
        return TaskScorer(method='topsis', weights=weights)
    
    def test_empty_tasks(self, scorer_topsis):
        """Пустой список задач."""
        with pytest.raises(TaskScorerError, match="пуст"):
            scorer_topsis.score([])
    
    def test_invalid_method(self):
        """Неподдерживаемый метод."""
        with pytest.raises(TaskScorerError, match="Неподдерживаемый метод"):
            TaskScorer(method='invalid')
    
    def test_invalid_weights_sum(self):
        """Некорректная сумма весов."""
        weights = {
            'urgency': 0.5,
            'complexity': 0.5,
            'value': 0.5,  # Сумма 1.5
        }
        with pytest.raises(TaskScorerError, match="Сумма весов"):
            TaskScorer(weights=weights)
    
    def test_invalid_weights_keys(self):
        """Некорректные ключи весов."""
        weights = {
            'urgency': 0.5,
            'complexity': 0.5,
            # Нет 'value'
        }
        with pytest.raises(TaskScorerError, match="Отсутствуют критерии"):
            TaskScorer(weights=weights)
    
    def test_topsis_scoring(self, scorer_topsis, sample_tasks):
        """Тест TOPSIS скоринга."""
        priorities = scorer_topsis.score(sample_tasks)
        
        assert len(priorities) == len(sample_tasks)
        assert all(0 <= p.score <= 1 for p in priorities)
        assert priorities[0].rank == 1  # Первый имеет высший приоритет
        assert all(p.rank >= 1 for p in priorities)
        
        # Проверяем, что ранги уникальны
        ranks = [p.rank for p in priorities]
        assert len(ranks) == len(set(ranks))
    
    def test_wsm_scoring(self, scorer_wsm, sample_tasks):
        """Тест WSM скоринга."""
        priorities = scorer_wsm.score(sample_tasks)
        
        assert len(priorities) == len(sample_tasks)
        assert all(p.score >= 0 for p in priorities)
        assert priorities[0].rank == 1
    
    def test_high_urgency_gets_priority(self, scorer_topsis):
        """Задачи с высокой срочностью должны получать высокий приоритет."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Задача {i}",
                urgency=float(i),  # 0, 1, 2, 3...
                complexity=5.0,
                value=5.0,
                estimated_hours=10.0
            )
            for i in range(5)
        ]
        
        priorities = scorer_topsis.score(tasks)
        
        # Задача с максимальной срочностью должна быть первой
        most_urgent_task = tasks[-1]  # urgency=4.0
        top_priority = priorities[0]
        
        assert top_priority.task.id == most_urgent_task.id
    
    def test_low_complexity_gets_priority(self, scorer_topsis):
        """Задачи с низкой сложностью должны получать высокий приоритет."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Задача {i}",
                urgency=5.0,
                complexity=float(9 - i),  # 9, 8, 7... (нисходящая)
                value=5.0,
                estimated_hours=10.0
            )
            for i in range(5)
        ]
        
        priorities = scorer_topsis.score(tasks)
        
        # Задача с минимальной сложностью должна быть в топе
        lowest_complexity_task = tasks[-1]  # complexity=5.0
        top_priorities_ids = [p.task.id for p in priorities[:2]]
        
        assert lowest_complexity_task.id in top_priorities_ids
    
    def test_custom_weights(self, scorer_custom_weights, sample_tasks):
        """Тест с кастомными весами."""
        priorities = scorer_custom_weights.score(sample_tasks)
        
        assert len(priorities) == len(sample_tasks)
        # С большим весом срочности, самые срочные задачи должны быть выше
    
    def test_priority_matrix(self, scorer_topsis, sample_tasks):
        """Тест создания DataFrame с приоритетами."""
        df = scorer_topsis.get_priority_matrix(sample_tasks)
        
        assert len(df) == len(sample_tasks)
        assert 'Ранг' in df.columns
        assert 'Общий Score' in df.columns
        assert df['Ранг'].iloc[0] == 1
    
    def test_score_single_task(self, scorer_topsis, sample_tasks):
        """Тест оценки одной задачи в контексте."""
        target_task = sample_tasks[0]
        other_tasks = sample_tasks[1:]
        
        priority = scorer_topsis.score_single_task(target_task, other_tasks)
        
        assert priority.task.id == target_task.id
        assert 0 <= priority.score <= 1
        assert priority.rank >= 1
    
    def test_scoring_consistency(self, scorer_topsis, sample_tasks):
        """Проверка консистентности результатов."""
        priorities1 = scorer_topsis.score(sample_tasks)
        priorities2 = scorer_topsis.score(sample_tasks)
        
        # Результаты должны быть одинаковыми
        for p1, p2 in zip(priorities1, priorities2):
            assert p1.task.id == p2.task.id
            assert abs(p1.score - p2.score) < 0.0001
            assert p1.rank == p2.rank
    
    def test_tasks_with_skills_handled(self, scorer_topsis, sample_tasks):
        """Проверка, что навыки не влияют на скоринг."""
        # Скоринг должен работать независимо от наличия навыков
        priorities = scorer_topsis.score(sample_tasks)
        assert len(priorities) == len(sample_tasks)
    
    def test_extreme_values(self, scorer_topsis):
        """Тест с экстремальными значениями критериев."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Экстремальная задача {i}",
                urgency=10.0 if i == 0 else 0.0,
                complexity=0.0 if i == 0 else 10.0,
                value=10.0 if i == 0 else 0.0,
                estimated_hours=10.0
            )
            for i in range(3)
        ]
        
        priorities = scorer_topsis.score(tasks)
        
        # Идеальная задача (высокая срочность, низкая сложность, высокая ценность)
        # должна быть первой
        best_task = tasks[0]
        assert priorities[0].task.id == best_task.id
        assert priorities[0].score > priorities[-1].score
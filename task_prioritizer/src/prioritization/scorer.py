"""
Модуль приоритизации задач с использованием scikit-criteria.
"""
from typing import List, Dict
import numpy as np
import pandas as pd

from src.models.task import Task, TaskPriority


class TaskScorerError(Exception):
    """Ошибка при скоринге задач."""
    pass


class TaskScorer:
    """
    Скорер задач на основе MCDA (Multi-Criteria Decision Analysis).
    
    Реализует два метода:
    - TOPSIS (Technique for Order Preference by Similarity to Ideal Solution)
    - WSM (Weighted Sum Model)
    
    Использует scikit-criteria если доступен, иначе pure numpy реализацию.
    """
    
    # Критерии и их направления оптимизации (1 = максимизация, -1 = минимизация)
    CRITERIA_DIRECTIONS = {
        'urgency': 1,       # Максимизация
        'complexity': -1,   # Минимизация
        'value': 1,         # Максимизация
    }
    
    # Веса критериев по умолчанию
    DEFAULT_WEIGHTS = {
        'urgency': 0.4,
        'complexity': 0.2,
        'value': 0.4,
    }
    
    def __init__(self, method: str = 'topsis', weights: Dict[str, float] = None):
        """
        Инициализация скорера.
        
        Args:
            method: Метод MCDA ('topsis' или 'wsm')
            weights: Веса критериев (словарь {критерий: вес})
        """
        self.method = method.lower()
        self.weights = weights or self.DEFAULT_WEIGHTS
        
        if self.method not in ['topsis', 'wsm']:
            raise TaskScorerError(f"Неподдерживаемый метод: {method}")
        
        self._validate_weights()
        
        # Проверяем доступность scikit-criteria
        self._use_skcriteria = self._check_skcriteria()
    
    def _check_skcriteria(self) -> bool:
        """Проверка доступности scikit-criteria."""
        try:
            import skcriteria
            return True
        except ImportError:
            return False
    
    def _validate_weights(self) -> None:
        """Валидация весов критериев."""
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.001:
            raise TaskScorerError(
                f"Сумма весов должна быть равна 1.0, текущая: {total}"
            )
        
        required_criteria = set(self.CRITERIA_DIRECTIONS.keys())
        provided_criteria = set(self.weights.keys())
        if required_criteria != provided_criteria:
            missing = required_criteria - provided_criteria
            extra = provided_criteria - required_criteria
            error_msg = []
            if missing:
                error_msg.append(f"Отсутствуют критерии: {missing}")
            if extra:
                error_msg.append(f"Лишние критерии: {extra}")
            raise TaskScorerError(". ".join(error_msg))
    
    def score(self, tasks: List[Task]) -> List[TaskPriority]:
        """
        Приоритизация списка задач.
        
        Args:
            tasks: Список задач для приоритизации
            
        Returns:
            Список TaskPriority с оценками и рангами
        """
        if not tasks:
            raise TaskScorerError("Список задач пуст")
        
        # Создаём матрицу решений
        matrix = self._create_decision_matrix(tasks)
        
        # Нормализуем матрицу
        normalized = self._normalize_matrix(matrix)
        
        # Применяем веса
        weighted = self._apply_weights(normalized)
        
        # Вычисляем scores в зависимости от метода
        if self.method == 'topsis':
            scores = self._topsis(weighted)
        else:  # wsm
            scores = self._wsm(weighted)
        
        # Создаём приоритеты
        priorities = self._create_priorities(tasks, scores)
        
        return priorities
    
    def _create_decision_matrix(self, tasks: List[Task]) -> np.ndarray:
        """Создание матрицы решений."""
        matrix = []
        for task in tasks:
            row = [
                task.urgency,
                task.complexity,
                task.value
            ]
            matrix.append(row)
        return np.array(matrix, dtype=float)
    
    def _normalize_matrix(self, matrix: np.ndarray) -> np.ndarray:
        """
        Нормализация матрицы методом vector normalization.
        Приводит значения к диапазону [0, 1].
        """
        # Для каждого столбца
        normalized = np.zeros_like(matrix, dtype=float)
        
        for j in range(matrix.shape[1]):
            col = matrix[:, j]
            col_min = col.min()
            col_max = col.max()
            
            if col_max - col_min == 0:
                # Все значения одинаковые
                normalized[:, j] = 0.5
            else:
                # Min-Max нормализация
                normalized[:, j] = (col - col_min) / (col_max - col_min)
        
        return normalized
    
    def _apply_weights(self, normalized_matrix: np.ndarray) -> np.ndarray:
        """Применение весов к нормализованной матрице."""
        weights_array = np.array([
            self.weights['urgency'],
            self.weights['complexity'],
            self.weights['value']
        ])
        return normalized_matrix * weights_array
    
    def _topsis(self, weighted_matrix: np.ndarray) -> np.ndarray:
        """
        TOPSIS метод.
        
        Идея: лучшее решение имеет кратчайшее расстояние до идеального
        и наибольшее до анти-идеального.
        """
        # Определяем идеальное и анти-идеальное решения
        ideal_best = np.zeros(weighted_matrix.shape[1])
        ideal_worst = np.zeros(weighted_matrix.shape[1])
        
        for j, direction in enumerate(self.CRITERIA_DIRECTIONS.values()):
            if direction == 1:  # Максимизация
                ideal_best[j] = weighted_matrix[:, j].max()
                ideal_worst[j] = weighted_matrix[:, j].min()
            else:  # Минимизация
                ideal_best[j] = weighted_matrix[:, j].min()
                ideal_worst[j] = weighted_matrix[:, j].max()
        
        # Расстояния до идеального и анти-идеального
        dist_best = np.sqrt(((weighted_matrix - ideal_best) ** 2).sum(axis=1))
        dist_worst = np.sqrt(((weighted_matrix - ideal_worst) ** 2).sum(axis=1))
        
        # Closeness coefficient (чем ближе к 1, тем лучше)
        scores = dist_worst / (dist_best + dist_worst + 1e-10)
        
        return scores
    
    def _wsm(self, weighted_matrix: np.ndarray) -> np.ndarray:
        """
        Weighted Sum Model.
        
        Просто сумма взвешенных значений с учётом направления оптимизации.
        """
        scores = np.zeros(weighted_matrix.shape[0])
        
        for j, direction in enumerate(self.CRITERIA_DIRECTIONS.values()):
            if direction == 1:  # Максимизация
                scores += weighted_matrix[:, j]
            else:  # Минимизация
                scores += (1 - weighted_matrix[:, j]) * self.weights[list(self.CRITERIA_DIRECTIONS.keys())[j]]
        
        # Нормализуем scores в [0, 1]
        if scores.max() - scores.min() > 0:
            scores = (scores - scores.min()) / (scores.max() - scores.min())
        else:
            scores = np.ones_like(scores) * 0.5
        
        return scores
    
    def _create_priorities(
        self, 
        tasks: List[Task], 
        scores: np.ndarray
    ) -> List[TaskPriority]:
        """Создание объектов TaskPriority."""
        priorities = []
        
        # Сортируем индексы по убыванию score
        sorted_indices = np.argsort(scores)[::-1]
        
        for rank, idx in enumerate(sorted_indices, start=1):
            task = tasks[idx]
            score = float(scores[idx])
            
            priority = TaskPriority(
                task=task,
                score=round(score, 4),
                rank=rank,
                urgency_score=task.urgency,
                complexity_score=task.complexity,
                value_score=task.value
            )
            priorities.append(priority)
        
        return sorted(priorities, key=lambda p: p.rank)
    
    def score_single_task(self, task: Task, all_tasks: List[Task]) -> TaskPriority:
        """Оценка одной задачи в контексте остальных."""
        if task not in all_tasks:
            all_tasks = all_tasks + [task]
        
        priorities = self.score(all_tasks)
        
        for priority in priorities:
            if priority.task.id == task.id:
                return priority
        
        raise TaskScorerError(f"Задача {task.id} не найдена в результатах")
    
    def get_priority_matrix(self, tasks: List[Task]) -> pd.DataFrame:
        """DataFrame с матрицей приоритетов для визуализации."""
        priorities = self.score(tasks)
        
        df_data = []
        for p in priorities:
            df_data.append({
                'Ранг': p.rank,
                'Задача': p.task.description[:50],
                'Срочность': p.urgency_score,
                'Сложность': p.complexity_score,
                'Ценность': p.value_score,
                'Общий Score': p.score,
                'ID задачи': str(p.task.id),
                'Часы': p.task.estimated_hours,
            })
        
        return pd.DataFrame(df_data)
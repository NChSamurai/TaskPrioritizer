"""
Оркестратор процесса приоритизации и распределения задач.
"""
from typing import List, Optional, Dict, Tuple
from datetime import datetime
import logging

from src.models.task import Task, TaskPriority
from src.models.executor import Executor
from src.models.allocation import Allocation
from src.prioritization.validator import PrioritizationValidator, PrioritizationValidationError
from src.prioritization.scorer import TaskScorer, TaskScorerError
from src.allocation.validator import AllocationValidator, AllocationValidationError
from src.allocation.solver import AllocationSolver, AllocationSolverError


# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaskPrioritizerError(Exception):
    """Общая ошибка пайплайна."""
    pass


class PipelineResult:
    """Результат выполнения пайплайна."""
    
    def __init__(
        self,
        success: bool,
        priorities: Optional[List[TaskPriority]] = None,
        allocation: Optional[Allocation] = None,
        errors: Optional[List[str]] = None,
        warnings: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ):
        self.success = success
        self.priorities = priorities or []
        self.allocation = allocation
        self.errors = errors or []
        self.warnings = warnings or []
        self.metadata = metadata or {}
        self.timestamp = datetime.now()
    
    @property
    def is_empty(self) -> bool:
        """Проверка на пустой результат."""
        return not self.priorities and self.allocation is None
    
    def to_dict(self) -> Dict:
        """Сериализация в словарь для API."""
        return {
            'success': self.success,
            'priorities_count': len(self.priorities),
            'allocation': {
                'assigned_tasks': self.allocation.assignment_count if self.allocation else 0,
                'unassigned_tasks': self.allocation.unassigned_count if self.allocation else 0,
                'total_score': self.allocation.total_score if self.allocation else 0.0,
            },
            'errors': self.errors,
            'warnings': self.warnings,
            'metadata': self.metadata,
            'timestamp': self.timestamp.isoformat(),
        }


class TaskPrioritizerOrchestrator:
    """
    Оркестратор полного цикла приоритизации и распределения задач.
    
    Порядок выполнения:
    1. Валидация задач (PrioritizationValidator)
    2. Приоритизация задач (TaskScorer)
    3. Валидация данных для распределения (AllocationValidator)
    4. Оптимальное распределение (AllocationSolver)
    """
    
    def __init__(
        self,
        scoring_method: str = 'topsis',
        scoring_weights: Optional[Dict[str, float]] = None,
        solver_time_limit: int = 60,
        allow_partial_assignment: bool = True,
        prioritize_skills: bool = True,
        strict_validation: bool = True
    ):
        """
        Инициализация оркестратора.
        
        Args:
            scoring_method: Метод MCDA ('topsis' или 'wsm')
            scoring_weights: Веса критериев для скоринга
            solver_time_limit: Лимит времени на решение (сек)
            allow_partial_assignment: Разрешить частичное назначение
            prioritize_skills: Приоритизировать соответствие навыков
            strict_validation: Строгая валидация (False - предупреждения вместо ошибок)
        """
        self.scoring_method = scoring_method
        self.scoring_weights = scoring_weights
        self.solver_time_limit = solver_time_limit
        self.allow_partial_assignment = allow_partial_assignment
        self.prioritize_skills = prioritize_skills
        self.strict_validation = strict_validation
        
        # Инициализация компонентов
        self.prioritization_validator = PrioritizationValidator()
        self.scorer = TaskScorer(
            method=scoring_method,
            weights=scoring_weights
        )
        self.allocation_validator = AllocationValidator()
        self.solver = AllocationSolver(
            time_limit=solver_time_limit,
            allow_partial_assignment=allow_partial_assignment,
            prioritize_skills=prioritize_skills
        )
    
    def run(
        self,
        tasks: List[Task],
        executors: List[Executor],
        validate_only: bool = False
    ) -> PipelineResult:
        """
        Запуск полного пайплайна.
        
        Args:
            tasks: Список задач
            executors: Список исполнителей
            validate_only: Только валидация, без оптимизации
            
        Returns:
            PipelineResult с результатами
        """
        errors = []
        warnings = []
        metadata = {
            'total_tasks': len(tasks),
            'total_executors': len(executors),
            'scoring_method': self.scoring_method,
        }
        
        logger.info(f"Запуск пайплайна: {len(tasks)} задач, {len(executors)} исполнителей")
        
        # Шаг 1: Валидация задач
        try:
            self._validate_tasks(tasks)
            logger.info("Валидация задач пройдена")
        except PrioritizationValidationError as e:
            if self.strict_validation:
                return PipelineResult(
                    success=False,
                    errors=[f"Ошибка валидации задач: {str(e)}"],
                    metadata=metadata
                )
            else:
                warnings.append(f"Предупреждение валидации задач: {str(e)}")
        
        # Шаг 2: Приоритизация
        try:
            priorities = self._prioritize_tasks(tasks)
            logger.info(f"Приоритизация завершена: {len(priorities)} задач")
        except TaskScorerError as e:
            return PipelineResult(
                success=False,
                errors=[f"Ошибка приоритизации: {str(e)}"],
                metadata=metadata
            )
        
        if validate_only:
            return PipelineResult(
                success=True,
                priorities=priorities,
                warnings=warnings,
                metadata=metadata
            )
        
        # Шаг 3: Валидация данных для распределения
        try:
            self._validate_allocation(tasks, executors)
            logger.info("Валидация распределения пройдена")
        except AllocationValidationError as e:
            if self.strict_validation:
                return PipelineResult(
                    success=False,
                    priorities=priorities,
                    errors=[f"Ошибка валидации распределения: {str(e)}"],
                    metadata=metadata
                )
            else:
                warnings.append(f"Предупреждение валидации распределения: {str(e)}")
        
        # Шаг 4: Оптимальное распределение
        try:
            allocation = self._allocate_tasks(tasks, executors, priorities)
            logger.info(
                f"Распределение завершено: "
                f"{allocation.assignment_count} назначено, "
                f"{allocation.unassigned_count} не назначено"
            )
        except AllocationSolverError as e:
            return PipelineResult(
                success=False,
                priorities=priorities,
                errors=[f"Ошибка распределения: {str(e)}"],
                metadata=metadata
            )
        
        # Добавляем метрики в метаданные
        summary = self.solver.get_assignment_summary(allocation)
        metadata.update(summary)
        
        return PipelineResult(
            success=True,
            priorities=priorities,
            allocation=allocation,
            warnings=warnings,
            metadata=metadata
        )
    
    def _validate_tasks(self, tasks: List[Task]) -> None:
        """Валидация задач."""
        self.prioritization_validator.validate(tasks)
    
    def _prioritize_tasks(self, tasks: List[Task]) -> List[TaskPriority]:
        """Приоритизация задач."""
        return self.scorer.score(tasks)
    
    def _validate_allocation(
        self,
        tasks: List[Task],
        executors: List[Executor]
    ) -> None:
        """Валидация данных для распределения."""
        self.allocation_validator.validate(tasks, executors)
    
    def _allocate_tasks(
        self,
        tasks: List[Task],
        executors: List[Executor],
        priorities: List[TaskPriority]
    ) -> Allocation:
        """Распределение задач."""
        return self.solver.solve(tasks, executors, priorities)
    
    def run_step_by_step(
        self,
        tasks: List[Task],
        executors: List[Executor]
    ) -> Tuple[PipelineResult, PipelineResult]:
        """
        Запуск пайплайна с промежуточным результатом.
        
        Returns:
            Tuple (результат приоритизации, финальный результат)
        """
        # Только приоритизация
        priority_result = self.run(tasks, executors, validate_only=True)
        
        if not priority_result.success:
            return priority_result, priority_result
        
        # Полный пайплайн
        full_result = self.run(tasks, executors, validate_only=False)
        
        return priority_result, full_result
    
    def add_task_and_reprioritize(
        self,
        new_task: Task,
        existing_tasks: List[Task],
        executors: List[Executor]
    ) -> PipelineResult:
        """
        Добавление новой задачи и пересчёт приоритетов.
        
        Args:
            new_task: Новая задача
            existing_tasks: Существующие задачи
            executors: Исполнители
            
        Returns:
            PipelineResult с обновлёнными результатами
        """
        # Валидируем новую задачу
        try:
            self.prioritization_validator.validate_task_solo(new_task)
        except PrioritizationValidationError as e:
            return PipelineResult(
                success=False,
                errors=[f"Новая задача невалидна: {str(e)}"]
            )
        
        # Добавляем задачу и запускаем пайплайн
        all_tasks = existing_tasks + [new_task]
        return self.run(all_tasks, executors)
    
    def remove_task_and_reprioritize(
        self,
        task_id: str,
        existing_tasks: List[Task],
        executors: List[Executor]
    ) -> PipelineResult:
        """
        Удаление задачи и пересчёт приоритетов.
        
        Args:
            task_id: ID удаляемой задачи
            existing_tasks: Существующие задачи
            executors: Исполнители
            
        Returns:
            PipelineResult с обновлёнными результатами
        """
        remaining_tasks = [
            t for t in existing_tasks if str(t.id) != task_id
        ]
        
        if len(remaining_tasks) == len(existing_tasks):
            return PipelineResult(
                success=False,
                errors=[f"Задача с ID {task_id} не найдена"]
            )
        
        return self.run(remaining_tasks, executors)
    
    def get_priority_matrix(self, tasks: List[Task]):
        """Получение DataFrame с приоритетами (для UI)."""
        return self.scorer.get_priority_matrix(tasks)
    
    def update_weights(self, new_weights: Dict[str, float]) -> None:
        """
        Обновление весов критериев без пересоздания оркестратора.
        
        Args:
            new_weights: Новые веса критериев
        """
        self.scorer = TaskScorer(
            method=self.scoring_method,
            weights=new_weights
        )
        logger.info(f"Веса обновлены: {new_weights}")


class TaskPrioritizerFacade:
    """
    Упрощённый фасад для быстрого использования.
    
    Пример:
        facade = TaskPrioritizerFacade()
        result = facade.process(tasks, executors)
        print(result.summary())
    """
    
    def __init__(self):
        self.orchestrator = TaskPrioritizerOrchestrator()
    
    def process(
        self,
        tasks: List[Task],
        executors: List[Executor]
    ) -> PipelineResult:
        """Быстрый запуск с настройками по умолчанию."""
        return self.orchestrator.run(tasks, executors)
    
    def process_with_custom_weights(
        self,
        tasks: List[Task],
        executors: List[Executor],
        urgency_weight: float = 0.4,
        complexity_weight: float = 0.2,
        value_weight: float = 0.4
    ) -> PipelineResult:
        """Запуск с кастомными весами."""
        weights = {
            'urgency': urgency_weight,
            'complexity': complexity_weight,
            'value': value_weight,
        }
        self.orchestrator.update_weights(weights)
        return self.orchestrator.run(tasks, executors)
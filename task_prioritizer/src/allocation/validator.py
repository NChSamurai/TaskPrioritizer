"""
Валидаторы для модуля распределения задач (линейное программирование).
"""
from typing import List
from src.models.task import Task
from src.models.executor import Executor


class AllocationValidationError(Exception):
    """Ошибка валидации данных для распределения."""
    pass


class AllocationValidator:
    """Валидатор входных данных для PuLP-солвера."""
    
    MAX_EXECUTORS = 100
    
    def validate(
        self, 
        tasks: List[Task], 
        executors: List[Executor]
    ) -> None:
        """
        Полная валидация данных для распределения.
        
        Args:
            tasks: Список задач
            executors: Список исполнителей
            
        Raises:
            AllocationValidationError: Если данные некорректны
        """
        self._validate_executors_not_empty(executors)
        self._validate_tasks_not_empty(tasks)
        self._validate_executors_count(executors)
        self._validate_executor_skills(executors)
        self._validate_total_capacity(tasks, executors)
        self._validate_skills_coverage(tasks, executors)
        self._validate_task_feasibility(tasks, executors)
    
    def _validate_executors_not_empty(self, executors: List[Executor]) -> None:
        """Проверка наличия исполнителей."""
        if not executors:
            raise AllocationValidationError("Список исполнителей не может быть пустым")
    
    def _validate_tasks_not_empty(self, tasks: List[Task]) -> None:
        """Проверка наличия задач."""
        if not tasks:
            raise AllocationValidationError("Список задач не может быть пустым")
    
    def _validate_executors_count(self, executors: List[Executor]) -> None:
        """Проверка количества исполнителей."""
        if len(executors) > self.MAX_EXECUTORS:
            raise AllocationValidationError(
                f"Слишком много исполнителей. "
                f"Максимум: {self.MAX_EXECUTORS}, получено: {len(executors)}"
            )
    
    def _validate_total_capacity(
        self, 
        tasks: List[Task], 
        executors: List[Executor]
    ) -> None:
        """
        Проверка достаточности общей ёмкости.
        Предупреждаем, если суммарная загрузка задач превышает доступную ёмкость.
        """
        total_hours_needed = sum(task.estimated_hours for task in tasks)
        total_available = sum(executor.available_capacity for executor in executors)
        
        if total_hours_needed > total_available:
            raise AllocationValidationError(
                f"Недостаточно ресурсов. "
                f"Требуется часов: {total_hours_needed:.1f}, "
                f"доступно: {total_available:.1f}"
            )
    
    def _validate_skills_coverage(
        self, 
        tasks: List[Task], 
        executors: List[Executor]
    ) -> None:
        """
        Проверка покрытия требуемых навыков.
        Для каждой задачи должен быть хотя бы один исполнитель с нужными навыками.
        """
        all_executor_skills = set()
        for executor in executors:
            all_executor_skills.update(executor.skills)
        
        uncovered_tasks = []
        for task in tasks:
            if task.required_skills:
                if not any(skill in all_executor_skills for skill in task.required_skills):
                    uncovered_tasks.append(task)
        
        if uncovered_tasks:
            tasks_desc = [
                f"'{t.description[:30]}...' (нужны: {t.required_skills})" 
                for t in uncovered_tasks
            ]
            raise AllocationValidationError(
                "Нет исполнителей с требуемыми навыками для задач:\n" + 
                "\n".join(tasks_desc)
            )
    
    def _validate_executor_skills(self, executors: List[Executor]) -> None:
        """Проверка, что у исполнителей указаны навыки."""
        no_skills = [e for e in executors if not e.skills]
        if no_skills:
            names = [e.name for e in no_skills]
            raise AllocationValidationError(
                f"У следующих исполнителей не указаны навыки: {names}"
            )
    
    def _validate_task_feasibility(
        self, 
        tasks: List[Task], 
        executors: List[Executor]
    ) -> None:
        """
        Проверка возможности выполнения каждой задачи.
        Задача должна помещаться в доступную ёмкость хотя бы одного исполнителя.
        """
        max_available = max(
            (executor.available_capacity for executor in executors),
            default=0
        )
        
        too_large_tasks = [
            task for task in tasks 
            if task.estimated_hours > max_available
        ]
        
        if too_large_tasks:
            tasks_desc = [
                f"'{t.description[:30]}...' ({t.estimated_hours}ч)" 
                for t in too_large_tasks
            ]
            raise AllocationValidationError(
                f"Задачи превышают максимальную доступную ёмкость ({max_available}ч):\n" +
                "\n".join(tasks_desc)
            )
    
    def validate_assignment(
        self, 
        task: Task, 
        executor: Executor
    ) -> None:
        """
        Проверка возможности назначения конкретной задачи исполнителю.
        
        Args:
            task: Задача
            executor: Исполнитель
            
        Raises:
            AllocationValidationError: Если назначение невозможно
        """
        # Проверка навыков
        if task.required_skills:
            has_skills = all(
                skill in executor.skills 
                for skill in task.required_skills
            )
            if not has_skills:
                missing = set(task.required_skills) - set(executor.skills)
                raise AllocationValidationError(
                    f"Исполнитель '{executor.name}' не имеет навыков: {missing}"
                )
        
        # Проверка ёмкости
        if task.estimated_hours > executor.available_capacity:
            raise AllocationValidationError(
                f"Недостаточно ёмкости у исполнителя '{executor.name}'. "
                f"Требуется: {task.estimated_hours}ч, "
                f"доступно: {executor.available_capacity}ч"
            )
        
        # Проверка лимита задач
        if executor.max_tasks is not None:
            # Здесь нужна дополнительная информация о текущем количестве задач
            # Пока просто проверяем, что лимит не 0
            if executor.max_tasks == 0:
                raise AllocationValidationError(
                    f"Исполнитель '{executor.name}' не может брать задачи "
                    f"(лимит: {executor.max_tasks})"
                )
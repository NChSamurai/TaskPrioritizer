"""
Валидаторы для модуля приоритизации задач.
"""
from typing import List
from src.models.task import Task


class PrioritizationValidationError(Exception):
    """Ошибка валидации данных для приоритизации."""
    pass


class PrioritizationValidator:
    """Валидатор входных данных для scikit-criteria."""
    
    MIN_TASKS = 2
    MAX_TASKS = 1000
    REQUIRED_CRITERIA = ['urgency', 'complexity', 'value']
    
    def validate(self, tasks: List[Task]) -> None:
        """
        Полная валидация списка задач.
        
        Args:
            tasks: Список задач для валидации
            
        Raises:
            PrioritizationValidationError: Если данные некорректны
        """
        self._validate_not_empty(tasks)
        self._validate_min_tasks(tasks)
        self._validate_max_tasks(tasks)
        self._validate_unique_ids(tasks)
        self._validate_criteria_variance(tasks)
        self._validate_no_extreme_outliers(tasks)
    
    def _validate_not_empty(self, tasks: List[Task]) -> None:
        """Проверка, что список задач не пуст."""
        if not tasks:
            raise PrioritizationValidationError("Список задач не может быть пустым")
    
    def _validate_min_tasks(self, tasks: List[Task]) -> None:
        """Проверка минимального количества задач."""
        if len(tasks) < self.MIN_TASKS:
            raise PrioritizationValidationError(
                f"Недостаточно задач для приоритизации. "
                f"Минимум: {self.MIN_TASKS}, получено: {len(tasks)}"
            )
    
    def _validate_max_tasks(self, tasks: List[Task]) -> None:
        """Проверка максимального количества задач."""
        if len(tasks) > self.MAX_TASKS:
            raise PrioritizationValidationError(
                f"Слишком много задач. "
                f"Максимум: {self.MAX_TASKS}, получено: {len(tasks)}"
            )
    
    def _validate_unique_ids(self, tasks: List[Task]) -> None:
        """Проверка уникальности ID задач."""
        ids = [task.id for task in tasks]
        duplicates = set([id for id in ids if ids.count(id) > 1])
        if duplicates:
            raise PrioritizationValidationError(
                f"Найдены дубликаты ID задач: {duplicates}"
            )
    
    def _validate_criteria_variance(self, tasks: List[Task]) -> None:
        """
        Проверка, что есть вариативность в критериях.
        Если все задачи имеют одинаковые оценки, приоритизация бессмысленна.
        """
        if len(tasks) < 2:
            return
        
        for criterion in self.REQUIRED_CRITERIA:
            values = [getattr(task, criterion) for task in tasks]
            if len(set(values)) == 1:
                raise PrioritizationValidationError(
                    f"Все задачи имеют одинаковое значение критерия '{criterion}': {values[0]}. "
                    f"Приоритизация невозможна."
                )
    
    def _validate_no_extreme_outliers(self, tasks: List[Task]) -> None:
        """
        Проверка на экстремальные выбросы.
        Предупреждаем, если одна задача сильно отличается от остальных.
        """
        if len(tasks) < 3:
            return
        
        import statistics
        
        warnings = []
        for criterion in self.REQUIRED_CRITERIA:
            values = [getattr(task, criterion) for task in tasks]
            mean = statistics.mean(values)
            stdev = statistics.stdev(values) if len(values) > 1 else 0
            
            for task in tasks:
                value = getattr(task, criterion)
                if stdev > 0 and abs(value - mean) > 3 * stdev:
                    warnings.append(
                        f"Задача '{task.description[:30]}...' имеет аномальное значение "
                        f"'{criterion}': {value} (среднее: {mean:.1f}, стд: {stdev:.1f})"
                    )
        
        if warnings:
            raise PrioritizationValidationError(
                "Обнаружены выбросы в данных:\n" + "\n".join(warnings)
            )
    
    def validate_task_solo(self, task: Task) -> None:
        """
        Валидация одной задачи.
        Используется при добавлении новой задачи в существующий список.
        
        Args:
            task: Задача для валидации
            
        Raises:
            PrioritizationValidationError: Если задача некорректна
        """
        if task.estimated_hours <= 0:
            raise PrioritizationValidationError(
                f"Задача '{task.description[:30]}...' имеет некорректную оценку часов: "
                f"{task.estimated_hours}"
            )
        
        if task.urgency == 0 and task.complexity == 0 and task.value == 0:
            raise PrioritizationValidationError(
                f"Задача '{task.description[:30]}...' имеет нулевые значения всех критериев"
            )
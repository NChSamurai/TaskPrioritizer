"""
Модуль распределения задач с использованием PuLP (Linear Programming).
"""
from typing import List, Dict, Tuple, Optional
import pulp
from datetime import datetime

from src.models.task import Task, TaskPriority
from src.models.executor import Executor
from src.models.allocation import Allocation, TaskAssignment, ExecutorLoad


class AllocationSolverError(Exception):
    """Ошибка при решении задачи распределения."""
    pass


class AllocationSolver:
    """
    Солвер для оптимального распределения задач по исполнителям.
    
    Использует Integer Linear Programming (ILP) для максимизации
    общей ценности назначенных задач при соблюдении ограничений.
    """
    
    def __init__(
        self,
        time_limit: int = 60,
        allow_partial_assignment: bool = True,
        prioritize_skills: bool = True
    ):
        """
        Инициализация солвера.
        
        Args:
            time_limit: Лимит времени на решение (секунды)
            allow_partial_assignment: Разрешить частичное назначение задач
            prioritize_skills: Приоритизировать соответствие навыков
        """
        self.time_limit = time_limit
        self.allow_partial_assignment = allow_partial_assignment
        self.prioritize_skills = prioritize_skills
    
    def solve(
        self,
        tasks: List[Task],
        executors: List[Executor],
        priorities: Optional[List[TaskPriority]] = None
    ) -> Allocation:
        """
        Решение задачи распределения.
        
        Args:
            tasks: Список задач
            executors: Список исполнителей
            priorities: Приоритеты задач (опционально, для целевой функции)
            
        Returns:
            Allocation с результатами распределения
            
        Raises:
            AllocationSolverError: Если решение не найдено
        """
        if not tasks or not executors:
            raise AllocationSolverError("Списки задач и исполнителей не могут быть пустыми")
        
        # Создаём модель
        prob = pulp.LpProblem("TaskAllocation", pulp.LpMaximize)
        
        # Создаём переменные решения: x[i][j] = 1 если задача i назначена исполнителю j
        x = self._create_decision_variables(tasks, executors, prob)
        
        # Целевая функция
        self._set_objective(prob, x, tasks, executors, priorities)
        
        # Ограничения
        self._add_assignment_constraints(prob, x, tasks, executors)
        self._add_capacity_constraints(prob, x, tasks, executors)
        self._add_skills_constraints(prob, x, tasks, executors)
        if not self.allow_partial_assignment:
            self._add_complete_assignment_constraint(prob, x, tasks)
        
        # Решаем
        return self._solve_model(prob, x, tasks, executors)
    
    def _create_decision_variables(
        self,
        tasks: List[Task],
        executors: List[Executor],
        prob: pulp.LpProblem
    ) -> Dict[Tuple[str, str], pulp.LpVariable]:
        """Создание бинарных переменных решения."""
        x = {}
        for task in tasks:
            for executor in executors:
                var_name = f"x_{task.id}_{executor.id}"
                # Cat='Binary' для бинарных переменных
                x[(str(task.id), str(executor.id))] = pulp.LpVariable(
                    var_name, cat='Binary'
                )
        return x
    
    def _set_objective(
        self,
        prob: pulp.LpProblem,
        x: Dict[Tuple[str, str], pulp.LpVariable],
        tasks: List[Task],
        executors: List[Executor],
        priorities: Optional[List[TaskPriority]] = None
    ) -> None:
        """
        Установка целевой функции.
        
        Максимизируем взвешенную сумму назначений с учётом:
        - Приоритета задачи (если есть)
        - Соответствия навыков
        - Загрузки исполнителя
        """
        # Создаём словарь приоритетов для быстрого доступа
        priority_dict = {}
        if priorities:
            for p in priorities:
                priority_dict[str(p.task.id)] = p.score
        
        # Коэффициенты целевой функции
        objective_terms = []
        
        for task in tasks:
            task_id = str(task.id)
            base_priority = priority_dict.get(task_id, 1.0)
            
            for executor in executors:
                var = x[(task_id, str(executor.id))]
                
                # Базовый коэффициент = приоритет задачи
                coef = base_priority
                
                # Бонус за соответствие навыков
                if self.prioritize_skills and task.required_skills:
                    skill_match = self._calculate_skill_match(task, executor)
                    coef *= (1.0 + skill_match)  # До +100% бонус
                
                # Штраф за высокую загрузку исполнителя
                utilization = executor.current_load / executor.capacity if executor.capacity > 0 else 1
                load_factor = 1.0 - (utilization * 0.5)  # До -50% штраф
                coef *= load_factor
                
                objective_terms.append(coef * var)
        
        prob += pulp.lpSum(objective_terms), "TotalPriority"
    
    def _calculate_skill_match(self, task: Task, executor: Executor) -> float:
        """Расчёт степени соответствия навыков (0.0 - 1.0)."""
        if not task.required_skills:
            return 1.0
        
        executor_skills = set(executor.skills)
        required_skills = set(task.required_skills)
        
        # Доля покрытых навыков
        covered = len(required_skills & executor_skills)
        total = len(required_skills)
        
        return covered / total if total > 0 else 0.0
    
    def _add_assignment_constraints(
        self,
        prob: pulp.LpProblem,
        x: Dict[Tuple[str, str], pulp.LpVariable],
        tasks: List[Task],
        executors: List[Executor]
    ) -> None:
        """Ограничения: каждая задача назначается не более чем одному исполнителю."""
        for task in tasks:
            task_id = str(task.id)
            task_vars = [
                x[(task_id, str(executor.id))] 
                for executor in executors
            ]
            
            if self.allow_partial_assignment:
                # Можно не назначать задачу (<= 1)
                prob += pulp.lpSum(task_vars) <= 1, f"Assign_{task_id}"
            else:
                # Обязательно назначить каждую задачу
                prob += pulp.lpSum(task_vars) == 1, f"Assign_{task_id}"
    
    def _add_capacity_constraints(
        self,
        prob: pulp.LpProblem,
        x: Dict[Tuple[str, str], pulp.LpVariable],
        tasks: List[Task],
        executors: List[Executor]
    ) -> None:
        """Ограничения по загрузке исполнителей."""
        for executor in executors:
            executor_id = str(executor.id)
            
            # Суммарные часы назначенных задач
            assigned_hours = []
            for task in tasks:
                var = x[(str(task.id), executor_id)]
                assigned_hours.append(task.estimated_hours * var)
            
            # Не превышать доступную ёмкость
            prob += (
                pulp.lpSum(assigned_hours) <= executor.available_capacity,
                f"Capacity_{executor_id}"
            )
            
            # Ограничение по количеству задач (если задано)
            if executor.max_tasks is not None:
                task_vars = [
                    x[(str(task.id), executor_id)]
                    for task in tasks
                ]
                prob += (
                    pulp.lpSum(task_vars) <= executor.max_tasks,
                    f"MaxTasks_{executor_id}"
                )
    
    def _add_skills_constraints(
        self,
        prob: pulp.LpProblem,
        x: Dict[Tuple[str, str], pulp.LpVariable],
        tasks: List[Task],
        executors: List[Executor]
    ) -> None:
        """
        Ограничения по навыкам.
        
        Задача может быть назначена исполнителю только если
        исполнитель обладает всеми необходимыми навыками.
        """
        for task in tasks:
            if not task.required_skills:
                continue
            
            task_id = str(task.id)
            required = set(task.required_skills)
            
            for executor in executors:
                executor_skills = set(executor.skills)
                
                # Если не хватает навыков, запрещаем назначение
                if not required.issubset(executor_skills):
                    prob += (
                        x[(task_id, str(executor.id))] == 0,
                        f"Skills_{task_id}_{executor.id}"
                    )
    
    def _add_complete_assignment_constraint(
        self,
        prob: pulp.LpProblem,
        x: Dict[Tuple[str, str], pulp.LpVariable],
        tasks: List[Task]
    ) -> None:
        """Ограничение: все задачи должны быть назначены."""
        all_vars = []
        for task in tasks:
            task_id = str(task.id)
            # Уже добавлено в _add_assignment_constraints с == 1
            pass  # Ограничение уже учтено выше
    
    def _solve_model(
        self,
        prob: pulp.LpProblem,
        x: Dict[Tuple[str, str], pulp.LpVariable],
        tasks: List[Task],
        executors: List[Executor]
    ) -> Allocation:
        """Решение модели и формирование результата."""
        # Решаем
        solver = pulp.PULP_CBC_CMD(
            msg=False,
            timeLimit=self.time_limit
        )
        status = prob.solve(solver)
        
        # Проверяем статус
        if status == pulp.LpStatusInfeasible:
            raise AllocationSolverError(
                "Невозможно найти допустимое решение. "
                "Проверьте ограничения по ёмкости и навыкам."
            )
        elif status == pulp.LpStatusNotSolved:
            raise AllocationSolverError("Не удалось решить задачу оптимизации.")
        
        # Извлекаем результаты
        return self._extract_solution(prob, x, tasks, executors)
    
    def _extract_solution(
        self,
        prob: pulp.LpProblem,
        x: Dict[Tuple[str, str], pulp.LpVariable],
        tasks: List[Task],
        executors: List[Executor]
    ) -> Allocation:
        """Извлечение решения из модели."""
        assignments = []
        assigned_task_ids = set()
        
        # Собираем назначения
        for task in tasks:
            task_id = str(task.id)
            for executor in executors:
                var = x[(task_id, str(executor.id))]
                if pulp.value(var) is not None and pulp.value(var) > 0.5:
                    assignment = TaskAssignment(
                        task=task,
                        executor=executor,
                        assigned_at=datetime.now()
                    )
                    assignments.append(assignment)
                    assigned_task_ids.add(task_id)
        
        # Неназначенные задачи
        unassigned_tasks = [
            task for task in tasks 
            if str(task.id) not in assigned_task_ids
        ]
        
        # Загрузка исполнителей
        executor_loads = self._calculate_executor_loads(
            executors, assignments
        )
        
        # Общий score
        total_score = pulp.value(prob.objective) if prob.objective else 0.0
        
        return Allocation(
            assignments=assignments,
            unassigned_tasks=unassigned_tasks,
            executor_loads=executor_loads,
            total_score=round(total_score, 4)
        )
    
    def _calculate_executor_loads(
        self,
        executors: List[Executor],
        assignments: List[TaskAssignment]
    ) -> List[ExecutorLoad]:
        """Расчёт загрузки исполнителей."""
        loads = []
        
        for executor in executors:
            # Суммируем часы назначенных задач
            assigned_hours = sum(
                a.task.estimated_hours 
                for a in assignments 
                if a.executor.id == executor.id
            )
            
            task_count = sum(
                1 for a in assignments 
                if a.executor.id == executor.id
            )
            
            # Процент загрузки
            total_load = executor.current_load + assigned_hours
            utilization = (total_load / executor.capacity * 100) if executor.capacity > 0 else 0
            
            load = ExecutorLoad(
                executor=executor,
                assigned_hours=assigned_hours,
                task_count=task_count,
                utilization=round(min(utilization, 100.0), 2)
            )
            loads.append(load)
        
        return loads
    
    def get_assignment_summary(self, allocation: Allocation) -> Dict:
        """
        Получение сводки по распределению.
        
        Returns:
            Словарь с метриками распределения
        """
        total_tasks = allocation.assignment_count + allocation.unassigned_count
        assignment_rate = (allocation.assignment_count / total_tasks * 100) if total_tasks > 0 else 0
        
        total_hours_assigned = sum(
            a.task.estimated_hours for a in allocation.assignments
        )
        
        total_hours_requested = total_hours_assigned + sum(
            t.estimated_hours for t in allocation.unassigned_tasks
        )
        
        avg_utilization = (
            sum(l.utilization for l in allocation.executor_loads) / len(allocation.executor_loads)
            if allocation.executor_loads else 0
        )
        
        return {
            'total_tasks': total_tasks,
            'assigned_tasks': allocation.assignment_count,
            'unassigned_tasks': allocation.unassigned_count,
            'assignment_rate': round(assignment_rate, 2),
            'total_hours_assigned': round(total_hours_assigned, 2),
            'total_hours_requested': round(total_hours_requested, 2),
            'avg_executor_utilization': round(avg_utilization, 2),
            'total_score': allocation.total_score,
        }
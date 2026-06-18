"""
Юнит-тесты для PuLP солвера распределения задач.
"""
import pytest
from uuid import UUID

from src.models.task import Task
from src.models.executor import Executor
from src.models.allocation import Allocation, TaskAssignment
from src.prioritization.scorer import TaskScorer
from src.allocation.solver import AllocationSolver, AllocationSolverError


class TestAllocationSolver:
    """Тесты солвера распределения."""
    
    @pytest.fixture
    def solver(self):
        """Базовый солвер."""
        return AllocationSolver(
            time_limit=30,
            allow_partial_assignment=True,
            prioritize_skills=True
        )
    
    @pytest.fixture
    def strict_solver(self):
        """Солвер с обязательным назначением всех задач."""
        return AllocationSolver(
            time_limit=30,
            allow_partial_assignment=False,
            prioritize_skills=True
        )
    
    def test_empty_inputs(self, solver):
        """Пустые входные данные."""
        with pytest.raises(AllocationSolverError, match="не могут быть пустыми"):
            solver.solve([], [])
    
    def test_simple_assignment(self, solver):
        """Простое распределение одной задачи."""
        tasks = [
            Task(
                id=UUID("123e4567-e89b-12d3-a456-426614174000"),
                description="Простая задача",
                urgency=5.0,
                complexity=3.0,
                value=8.0,
                estimated_hours=10.0,
                required_skills=["python"]
            )
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Разработчик",
                capacity=40.0,
                skills=["python", "testing"],
                current_load=0.0
            )
        ]
        
        allocation = solver.solve(tasks, executors)
        
        assert allocation.assignment_count == 1
        assert allocation.unassigned_count == 0
        assert allocation.total_score > 0
    
    def test_skills_mismatch(self, solver):
        """Задача не может быть назначена из-за нехватки навыков."""
        tasks = [
            Task(
                id=UUID("123e4567-e89b-12d3-a456-426614174000"),
                description="Специализированная задача",
                urgency=8.0,
                complexity=5.0,
                value=9.0,
                estimated_hours=10.0,
                required_skills=["rust", "blockchain"]
            )
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Python Dev",
                capacity=40.0,
                skills=["python", "javascript"],
                current_load=0.0
            )
        ]
        
        allocation = solver.solve(tasks, executors)
        
        # Задача не должна быть назначена
        assert allocation.assignment_count == 0
        assert allocation.unassigned_count == 1
    
    def test_capacity_constraint(self, solver):
        """Ограничение по ёмкости исполнителя."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Большая задача {i}",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=30.0  # Занимает почти всю ёмкость
            )
            for i in range(3)
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Разработчик",
                capacity=40.0,
                skills=["general"],
                current_load=0.0
            )
        ]
        
        allocation = solver.solve(tasks, executors)
        
        # Только одна задача может быть назначена (40 часов ёмкости)
        assert allocation.assignment_count == 1
        assert allocation.unassigned_count == 2
    
    def test_priority_based_assignment(self, solver, sample_tasks, sample_executors):
        """Распределение с учётом приоритетов."""
        # Сначала приоритизируем задачи
        scorer = TaskScorer(method='topsis')
        priorities = scorer.score(sample_tasks)
        
        allocation = solver.solve(sample_tasks, sample_executors, priorities)
        
        # Должны быть назначены задачи с наивысшим приоритетом
        assert allocation.assignment_count > 0
        assert allocation.total_score > 0
        
        # Проверяем, что самые приоритетные задачи назначены
        assigned_ids = {str(a.task.id) for a in allocation.assignments}
        top_priority_ids = {str(p.task.id) for p in priorities[:2]}
        
        # Хотя бы одна из топ-2 задач должна быть назначена
        assert len(assigned_ids & top_priority_ids) > 0
    
    def test_executor_max_tasks(self, solver):
        """Ограничение по максимальному количеству задач."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Маленькая задача {i}",
                urgency=5.0,
                complexity=2.0,
                value=5.0,
                estimated_hours=5.0
            )
            for i in range(10)
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Разработчик",
                capacity=40.0,
                skills=["general"],
                current_load=0.0,
                max_tasks=3  # Максимум 3 задачи
            )
        ]
        
        allocation = solver.solve(tasks, executors)
        
        # Не больше max_tasks задач
        assert allocation.assignment_count <= 3
        
        # Проверяем загрузку
        executor_load = allocation.executor_loads[0]
        assert executor_load.task_count <= 3
    
    def test_multiple_executors(self, solver):
        """Распределение между несколькими исполнителями."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Задача {i}",
                urgency=float(10 - i),
                complexity=float(i),
                value=float(5 + i % 5),
                estimated_hours=10.0,
                required_skills=["python"] if i % 2 == 0 else ["frontend"]
            )
            for i in range(4)
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Python Dev",
                capacity=30.0,
                skills=["python", "backend"],
                current_load=0.0
            ),
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174002"),
                name="Frontend Dev",
                capacity=30.0,
                skills=["frontend", "react"],
                current_load=0.0
            )
        ]
        
        allocation = solver.solve(tasks, executors)
        
        # Проверяем, что задачи распределены по навыкам
        for assignment in allocation.assignments:
            if "python" in assignment.task.required_skills:
                assert "python" in assignment.executor.skills
            if "frontend" in assignment.task.required_skills:
                assert "frontend" in assignment.executor.skills
    
    def test_partial_assignment(self, solver):
        """Частичное назначение при нехватке ресурсов."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-42661417400{i}"),
                description=f"Задача {i}",
                urgency=5.0,
                complexity=5.0,
                value=5.0,
                estimated_hours=30.0
            )
            for i in range(5)
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Разработчик",
                capacity=40.0,
                skills=["general"],
                current_load=0.0
            )
        ]
        
        allocation = solver.solve(tasks, executors)
        
        # Должна быть назначена только одна задача (40 часов)
        assert allocation.assignment_count == 1
        assert allocation.unassigned_count == 4
    
    def test_complete_assignment_required(self, strict_solver):
        """Обязательное назначение всех задач."""
        tasks = [
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-426614174000"),
                description="Задача 1",
                urgency=5.0,
                complexity=3.0,
                value=8.0,
                estimated_hours=10.0,
                required_skills=["python"]
            ),
            Task(
                id=UUID(f"123e4567-e89b-12d3-a456-426614174001"),
                description="Задача 2",
                urgency=3.0,
                complexity=4.0,
                value=6.0,
                estimated_hours=15.0,
                required_skills=["python"]
            )
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Разработчик",
                capacity=40.0,
                skills=["python"],
                current_load=0.0
            )
        ]
        
        allocation = strict_solver.solve(tasks, executors)
        
        # Все задачи должны быть назначены
        assert allocation.assignment_count == 2
        assert allocation.unassigned_count == 0
    
    def test_assignment_summary(self, solver, sample_tasks, sample_executors):
        """Тест сводки распределения."""
        scorer = TaskScorer(method='topsis')
        priorities = scorer.score(sample_tasks)
        
        allocation = solver.solve(sample_tasks, sample_executors, priorities)
        summary = solver.get_assignment_summary(allocation)
        
        assert 'total_tasks' in summary
        assert 'assigned_tasks' in summary
        assert 'assignment_rate' in summary
        assert 'avg_executor_utilization' in summary
        assert 0 <= summary['assignment_rate'] <= 100
    
    def test_executor_load_calculation(self, solver):
        """Проверка расчёта загрузки исполнителей."""
        tasks = [
            Task(
                id=UUID("123e4567-e89b-12d3-a456-426614174000"),
                description="Задача",
                urgency=5.0,
                complexity=3.0,
                value=8.0,
                estimated_hours=20.0,
                required_skills=["python"]
            )
        ]
        
        executors = [
            Executor(
                id=UUID("223e4567-e89b-12d3-a456-426614174001"),
                name="Разработчик",
                capacity=40.0,
                skills=["python"],
                current_load=10.0  # Уже загружен на 10 часов
            )
        ]
        
        allocation = solver.solve(tasks, executors)
        
        assert len(allocation.executor_loads) == 1
        load = allocation.executor_loads[0]
        
        # 10 (текущая) + 20 (новая) = 30 из 40 = 75%
        assert load.assigned_hours == 20.0
        assert load.task_count == 1
        assert load.utilization == 75.0
    
    def test_skill_match_coefficient(self, solver):
        """Проверка коэффициента соответствия навыков."""
        task = Task(
            description="Тестовая задача",
            urgency=8.0,
            complexity=3.0,
            value=9.0,
            estimated_hours=10.0,
            required_skills=["python", "database", "api"]
        )
        
        executor = Executor(
            name="Разработчик",
            capacity=40.0,
            skills=["python", "database"]  # Нет "api"
        )
        
        match = solver._calculate_skill_match(task, executor)
        
        # Должно быть 2/3 покрыто
        assert abs(match - 2/3) < 0.01
    
    def test_full_skill_match(self, solver):
        """Полное соответствие навыков."""
        task = Task(
            description="Тестовая задача",
            urgency=8.0,
            complexity=3.0,
            value=9.0,
            estimated_hours=10.0,
            required_skills=["python", "api"]
        )
        
        executor = Executor(
            name="Разработчик",
            capacity=40.0,
            skills=["python", "api", "database"]
        )
        
        match = solver._calculate_skill_match(task, executor)
        
        assert abs(match - 1.0) < 0.01
    
    def test_no_skills_required(self, solver):
        """Задача без требований к навыкам."""
        task = Task(
            description="Простая задача",
            urgency=5.0,
            complexity=3.0,
            value=7.0,
            estimated_hours=5.0,
            required_skills=[]
        )
        
        executor = Executor(
            name="Разработчик",
            capacity=40.0,
            skills=["python"]
        )
        
        match = solver._calculate_skill_match(task, executor)
        
        assert abs(match - 1.0) < 0.01
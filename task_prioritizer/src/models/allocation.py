"""
Модели распределения задач.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from .executor import Executor, ExecutorLoad
from .task import Task


class TaskAssignment(BaseModel):
    """Назначение задачи исполнителю."""
    
    task: Task
    executor: Executor
    assigned_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        arbitrary_types_allowed = True


class Allocation(BaseModel):
    """Результат распределения задач."""
    
    id: UUID = Field(default_factory=uuid4)
    assignments: list[TaskAssignment] = Field(default_factory=list)
    unassigned_tasks: list[Task] = Field(default_factory=list)
    executor_loads: list[ExecutorLoad] = Field(default_factory=list)
    total_score: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=datetime.now)
    
    @property
    def assignment_count(self) -> int:
        """Количество назначенных задач."""
        return len(self.assignments)
    
    @property
    def unassigned_count(self) -> int:
        """Количество неназначенных задач."""
        return len(self.unassigned_tasks)
    
    class Config:
        arbitrary_types_allowed = True
"""
Модели задач для TaskPrioritizer.
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class TaskStatus(str, Enum):
    """Статус задачи."""
    NEW = "new"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class Task(BaseModel):
    """Задача для приоритизации и распределения."""
    
    id: UUID = Field(default_factory=uuid4)
    description: str = Field(..., min_length=1, max_length=500)
    urgency: float = Field(..., ge=0, le=10)
    complexity: float = Field(..., ge=0, le=10)
    value: float = Field(..., ge=0, le=10)
    required_skills: list[str] = Field(default_factory=list)
    estimated_hours: float = Field(..., gt=0)
    status: TaskStatus = Field(default=TaskStatus.NEW)
    created_at: datetime = Field(default_factory=datetime.now)
    
    @validator('required_skills')
    def skills_not_empty_strings(cls, v):
        """Все скиллы должны быть непустыми строками."""
        for skill in v:
            if not skill.strip():
                raise ValueError('Навыки не могут быть пустыми строками')
        return [s.lower().strip() for s in v]
    
    @property
    def criteria_vector(self) -> list[float]:
        """Возвращает вектор критериев для scikit-criteria."""
        return [self.urgency, self.complexity, self.value]
    
    class Config:
        schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "description": "Добавить систему аутентификации",
                "urgency": 8.5,
                "complexity": 6.0,
                "value": 9.0,
                "required_skills": ["python", "auth"],
                "estimated_hours": 20.0,
                "status": "new"
            }
        }


class TaskPriority(BaseModel):
    """Приоритет задачи с оценками по критериям."""
    
    task: Task
    score: float = Field(..., ge=0)
    rank: int = Field(..., ge=1)
    urgency_score: float = Field(..., ge=0, le=10)
    complexity_score: float = Field(..., ge=0, le=10)
    value_score: float = Field(..., ge=0, le=10)
    
    class Config:
        arbitrary_types_allowed = True
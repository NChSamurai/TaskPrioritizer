"""
Модели исполнителей для TaskPrioritizer.
"""
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class Executor(BaseModel):
    """Исполнитель задач."""
    
    id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., min_length=1, max_length=100)
    capacity: float = Field(..., gt=0)  # доступные часы
    skills: list[str] = Field(default_factory=list)
    current_load: float = Field(default=0, ge=0)  # текущая загрузка
    max_tasks: Optional[int] = Field(default=None, gt=0)  # макс. кол-во задач
    
    @validator('current_load')
    def load_not_exceed_capacity(cls, v, values):
        """Текущая загрузка не должна превышать ёмкость."""
        if 'capacity' in values and v > values['capacity']:
            raise ValueError(
                f'Текущая загрузка ({v}) не может превышать ёмкость ({values["capacity"]})'
            )
        return v
    
    @validator('skills')
    def skills_not_empty_strings(cls, v):
        """Все скиллы должны быть непустыми строками."""
        for skill in v:
            if not skill.strip():
                raise ValueError('Навыки не могут быть пустыми строками')
        return [s.lower().strip() for s in v]
    
    @property
    def available_capacity(self) -> float:
        """Доступная ёмкость с учётом текущей загрузки."""
        return max(0, self.capacity - self.current_load)
    
    @property
    def is_available(self) -> bool:
        """Доступен ли исполнитель для новых задач."""
        return self.available_capacity > 0
    
    class Config:
        schema_extra = {
            "example": {
                "id": "223e4567-e89b-12d3-a456-426614174001",
                "name": "Анна Петрова",
                "capacity": 40.0,
                "skills": ["python", "auth", "database"],
                "current_load": 15.0,
                "max_tasks": 5
            }
        }


class ExecutorLoad(BaseModel):
    """Загрузка исполнителя."""
    
    executor: Executor
    assigned_hours: float = Field(default=0, ge=0)
    task_count: int = Field(default=0, ge=0)
    utilization: float = Field(default=0, ge=0, le=100)  # процент загрузки
    
    class Config:
        arbitrary_types_allowed = True
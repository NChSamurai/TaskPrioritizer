"""
Модуль распределения задач.
"""
from .validator import AllocationValidator, AllocationValidationError
from .solver import AllocationSolver, AllocationSolverError

__all__ = [
    'AllocationValidator',
    'AllocationValidationError',
    'AllocationSolver',
    'AllocationSolverError',
]
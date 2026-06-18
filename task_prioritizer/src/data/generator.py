"""
Генератор тестовых данных для демонстрации.
"""
import random
from typing import List, Tuple
from uuid import uuid4

from src.models.task import Task
from src.models.executor import Executor


# Предопределённые наборы данных
SAMPLE_SKILLS = [
    "python", "javascript", "typescript", "react", "vue",
    "angular", "node.js", "django", "flask", "fastapi",
    "postgresql", "mongodb", "redis", "docker", "kubernetes",
    "aws", "azure", "gcp", "terraform", "ansible",
    "ci/cd", "git", "linux", "bash", "sql",
    "rest api", "graphql", "websocket", "grpc", "oauth",
    "machine learning", "data science", "nlp", "computer vision",
    "devops", "agile", "scrum", "testing", "security"
]

SAMPLE_TASK_TEMPLATES = [
    {
        "description": "Реализовать систему аутентификации через OAuth 2.0",
        "skills": ["python", "oauth", "security"],
        "base_hours": 25
    },
    {
        "description": "Оптимизировать запросы к базе данных PostgreSQL",
        "skills": ["postgresql", "sql", "python"],
        "base_hours": 15
    },
    {
        "description": "Разработать REST API для мобильного приложения",
        "skills": ["rest api", "python", "fastapi"],
        "base_hours": 30
    },
    {
        "description": "Создать дашборд для аналитики продаж",
        "skills": ["react", "typescript", "rest api"],
        "base_hours": 20
    },
    {
        "description": "Настроить CI/CD пайплайн в GitLab",
        "skills": ["ci/cd", "docker", "git", "devops"],
        "base_hours": 12
    },
    {
        "description": "Мигрировать инфраструктуру в AWS",
        "skills": ["aws", "terraform", "docker", "kubernetes"],
        "base_hours": 40
    },
    {
        "description": "Добавить систему уведомлений через WebSocket",
        "skills": ["websocket", "python", "redis"],
        "base_hours": 18
    },
    {
        "description": "Реализовать полнотекстовый поиск через Elasticsearch",
        "skills": ["python", "elasticsearch", "docker"],
        "base_hours": 22
    },
    {
        "description": "Разработать админ-панель для управления контентом",
        "skills": ["react", "typescript", "rest api"],
        "base_hours": 35
    },
    {
        "description": "Внедрить кэширование через Redis",
        "skills": ["redis", "python", "django"],
        "base_hours": 10
    },
    {
        "description": "Написать unit-тесты для модуля оплаты",
        "skills": ["python", "testing", "pytest"],
        "base_hours": 15
    },
    {
        "description": "Оптимизировать Docker образы для production",
        "skills": ["docker", "devops", "linux"],
        "base_hours": 8
    },
    {
        "description": "Реализовать экспорт отчетов в PDF и Excel",
        "skills": ["python", "django", "rest api"],
        "base_hours": 12
    },
    {
        "description": "Настроить мониторинг и алертинг в Grafana",
        "skills": ["devops", "docker", "linux"],
        "base_hours": 15
    },
    {
        "description": "Разработать интеграцию с платёжной системой Stripe",
        "skills": ["python", "rest api", "security"],
        "base_hours": 20
    }
]

SAMPLE_EXECUTOR_NAMES = [
    "Анна Петрова",
    "Иван Сидоров", 
    "Мария Иванова",
    "Пётр Смирнов",
    "Елена Кузнецова",
    "Дмитрий Волков",
    "Ольга Соколова",
    "Алексей Морозов"
]

SAMPLE_EXECUTOR_SKILLS = [
    ["python", "django", "fastapi", "postgresql", "redis", "testing"],
    ["javascript", "typescript", "react", "vue", "node.js"],
    ["python", "flask", "mongodb", "redis", "docker"],
    ["devops", "docker", "kubernetes", "aws", "terraform", "ci/cd"],
    ["python", "django", "postgresql", "celery", "redis"],
    ["react", "angular", "typescript", "graphql", "rest api"],
    ["python", "fastapi", "postgresql", "docker", "security"],
    ["devops", "aws", "azure", "kubernetes", "terraform", "linux"]
]


class DemoDataGenerator:
    """Генератор демонстрационных данных."""
    
    @staticmethod
    def generate_tasks(count: int = 8) -> List[Task]:
        """
        Генерация случайных задач.
        
        Args:
            count: Количество задач
            
        Returns:
            Список задач
        """
        tasks = []
        templates = random.sample(
            SAMPLE_TASK_TEMPLATES, 
            min(count, len(SAMPLE_TASK_TEMPLATES))
        )
        
        for i, template in enumerate(templates):
            task = Task(
                description=template["description"],
                urgency=round(random.uniform(1, 10), 1),
                complexity=round(random.uniform(1, 10), 1),
                value=round(random.uniform(1, 10), 1),
                estimated_hours=template["base_hours"] + random.randint(-5, 10),
                required_skills=template["skills"][:random.randint(2, len(template["skills"]))]
            )
            tasks.append(task)
        
        return tasks
    
    @staticmethod
    def generate_executors(count: int = 4) -> List[Executor]:
        """
        Генерация случайных исполнителей.
        
        Args:
            count: Количество исполнителей
            
        Returns:
            Список исполнителей
        """
        executors = []
        count = min(count, len(SAMPLE_EXECUTOR_NAMES))
        
        for i in range(count):
            executor = Executor(
                name=SAMPLE_EXECUTOR_NAMES[i],
                capacity=random.choice([30, 35, 40, 45]),
                skills=SAMPLE_EXECUTOR_SKILLS[i][:random.randint(3, 6)],
                current_load=round(random.uniform(0, 15), 1),
                max_tasks=random.choice([None, 3, 4, 5])
            )
            executors.append(executor)
        
        return executors
    
    @staticmethod
    def get_preset_dataset(preset: str = "small") -> Tuple[List[Task], List[Executor]]:
        """
        Получение предустановленного набора данных.
        
        Args:
            preset: Тип набора ('small', 'medium', 'large', 'balanced')
            
        Returns:
            Tuple (tasks, executors)
        """
        presets = {
            "small": (5, 3),
            "medium": (10, 5),
            "large": (20, 8),
            "balanced": (8, 4)
        }
        
        if preset not in presets:
            preset = "small"
        
        task_count, executor_count = presets[preset]
        
        # Фиксируем seed для воспроизводимости
        random.seed(42)
        
        tasks = DemoDataGenerator.generate_tasks(task_count)
        random.seed(123)
        executors = DemoDataGenerator.generate_executors(executor_count)
        
        return tasks, executors
    
    @staticmethod
    def get_realistic_scenario() -> Tuple[List[Task], List[Executor]]:
        """
        Реалистичный сценарий: команда из 4 разработчиков, 
        8 задач разного профиля.
        """
        tasks = [
            Task(
                description="Исправить критический баг в системе оплаты",
                urgency=10.0,
                complexity=7.0,
                value=10.0,
                estimated_hours=6.0,
                required_skills=["python", "django", "stripe"]
            ),
            Task(
                description="Добавить экспорт данных в Excel",
                urgency=4.0,
                complexity=3.0,
                value=6.0,
                estimated_hours=8.0,
                required_skills=["python", "django"]
            ),
            Task(
                description="Реализовать OAuth авторизацию через Google",
                urgency=7.0,
                complexity=6.0,
                value=8.0,
                estimated_hours=20.0,
                required_skills=["python", "oauth", "security"]
            ),
            Task(
                description="Оптимизировать скорость загрузки главной страницы",
                urgency=6.0,
                complexity=5.0,
                value=7.0,
                estimated_hours=12.0,
                required_skills=["react", "typescript"]
            ),
            Task(
                description="Настроить автоматический деплой через GitHub Actions",
                urgency=5.0,
                complexity=4.0,
                value=7.0,
                estimated_hours=10.0,
                required_skills=["devops", "docker", "ci/cd"]
            ),
            Task(
                description="Обновить документацию API",
                urgency=3.0,
                complexity=2.0,
                value=4.0,
                estimated_hours=5.0,
                required_skills=["python", "rest api"]
            ),
            Task(
                description="Реализовать WebSocket для real-time уведомлений",
                urgency=8.0,
                complexity=8.0,
                value=9.0,
                estimated_hours=25.0,
                required_skills=["python", "websocket", "redis"]
            ),
            Task(
                description="Написать интеграционные тесты",
                urgency=5.0,
                complexity=4.0,
                value=5.0,
                estimated_hours=15.0,
                required_skills=["python", "testing"]
            ),
        ]
        
        executors = [
            Executor(
                name="Анна Петрова",
                capacity=40.0,
                skills=["python", "django", "fastapi", "postgresql", "redis", "testing", "rest api"],
                current_load=10.0,
                max_tasks=4
            ),
            Executor(
                name="Иван Сидоров",
                capacity=35.0,
                skills=["react", "typescript", "javascript", "vue", "node.js"],
                current_load=5.0,
                max_tasks=3
            ),
            Executor(
                name="Мария Иванова",
                capacity=40.0,
                skills=["python", "flask", "oauth", "security", "stripe", "websocket"],
                current_load=15.0,
                max_tasks=3
            ),
            Executor(
                name="Пётр Смирнов",
                capacity=30.0,
                skills=["devops", "docker", "kubernetes", "ci/cd", "aws", "terraform"],
                current_load=8.0,
                max_tasks=2
            ),
        ]
        
        return tasks, executors
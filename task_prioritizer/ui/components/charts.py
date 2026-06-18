"""
Визуализации и графики.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import List
from src.models.task import TaskPriority
from src.models.allocation import Allocation


def plot_priority_chart(priorities: List[TaskPriority]):
    """График приоритетов задач."""
    df = pd.DataFrame([
        {
            'Задача': p.task.description[:40],
            'Score': p.score,
            'Срочность': p.urgency_score,
            'Сложность': p.complexity_score,
            'Ценность': p.value_score,
            'Ранг': p.rank
        }
        for p in sorted(priorities, key=lambda x: x.rank)
    ])
    
    fig = px.bar(
        df,
        x='Задача',
        y='Score',
        color='Ранг',
        title='Приоритеты задач (Score)',
        color_continuous_scale='RdYlGn',
        text=df['Score'].round(3)
    )
    fig.update_traces(textposition='outside')
    fig.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)


def plot_criteria_radar(priorities: List[TaskPriority]):
    """Радарная диаграмма критериев."""
    if not priorities:
        return
    
    # Берём топ-5 задач
    top_priorities = sorted(priorities, key=lambda x: x.rank)[:5]
    
    categories = ['Срочность', 'Сложность', 'Ценность']
    
    fig = go.Figure()
    
    for p in top_priorities:
        fig.add_trace(go.Scatterpolar(
            r=[p.urgency_score, p.complexity_score, p.value_score],
            theta=categories,
            fill='toself',
            name=p.task.description[:30]
        ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 10]
            )
        ),
        title='Топ-5 задач по критериям'
    )
    st.plotly_chart(fig, use_container_width=True)


def plot_allocation_pie(allocation: Allocation):
    """Круговая диаграмма распределения задач."""
    labels = ['Назначены', 'Не назначены']
    values = [allocation.assignment_count, allocation.unassigned_count]
    
    fig = px.pie(
        names=labels,
        values=values,
        title='Распределение задач',
        color_discrete_sequence=['#00CC96', '#EF553B']
    )
    st.plotly_chart(fig, use_container_width=True)


def plot_executor_load(allocation: Allocation):
    """График загрузки исполнителей."""
    df = pd.DataFrame([
        {
            'Исполнитель': load.executor.name,
            'Загрузка %': load.utilization,
            'Назначено часов': load.assigned_hours,
            'Количество задач': load.task_count
        }
        for load in allocation.executor_loads
    ])
    
    fig = px.bar(
        df,
        x='Исполнитель',
        y='Загрузка %',
        color='Количество задач',
        title='Загрузка исполнителей',
        text=df['Загрузка %'].round(1).astype(str) + '%',
        color_continuous_scale='Blues'
    )
    fig.update_traces(textposition='outside')
    fig.add_hline(
        y=80, 
        line_dash="dash", 
        line_color="red",
        annotation_text="Критическая загрузка (80%)"
    )
    st.plotly_chart(fig, use_container_width=True)


def plot_gantt_chart(allocation: Allocation):
    """Диаграмма Ганта распределения задач."""
    if not allocation.assignments:
        st.info("Нет назначенных задач для отображения")
        return
    
    # Группируем задачи по исполнителям
    from collections import defaultdict
    import plotly.graph_objects as go
    
    executor_tasks = defaultdict(list)
    executor_timeline = defaultdict(float)
    
    # Распределяем задачи последовательно для каждого исполнителя
    for assignment in allocation.assignments:
        executor_name = assignment.executor.name
        task_info = {
            'name': assignment.task.description[:50],
            'hours': assignment.task.estimated_hours,
            'start': executor_timeline[executor_name],
            'end': executor_timeline[executor_name] + assignment.task.estimated_hours
        }
        executor_tasks[executor_name].append(task_info)
        executor_timeline[executor_name] = task_info['end']
    
    # Создаём фигуру
    fig = go.Figure()
    
    # Цвета для задач
    colors = px.colors.qualitative.Plotly
    
    for executor_idx, (executor_name, tasks) in enumerate(executor_tasks.items()):
        for task_idx, task in enumerate(tasks):
            color_idx = (executor_idx * len(tasks) + task_idx) % len(colors)
            
            fig.add_trace(go.Bar(
                name=task['name'],
                y=[executor_name],
                x=[task['hours']],
                orientation='h',
                base=task['start'],
                marker=dict(
                    color=colors[color_idx],
                    line=dict(color='black', width=1)
                ),
                text=task['name'],
                textposition='inside',
                insidetextanchor='middle',
                textfont=dict(size=10, color='white'),
                hovertext=f"Задача: {task['name']}<br>Часы: {task['hours']}<br>Начало: {task['start']}<br>Конец: {task['end']}",
                hoverinfo='text',
                showlegend=True,
                legendgroup=task['name']
            ))
    
    fig.update_layout(
        title='Диаграмма Ганта распределения задач',
        xaxis_title='Часы',
        yaxis_title='Исполнитель',
        barmode='stack',
        height=800,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    st.plotly_chart(fig, use_container_width=True)
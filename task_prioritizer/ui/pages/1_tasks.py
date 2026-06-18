import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from ui.components.forms import task_input_form
from ui.components.utils import display_tasks_table
from ui.state import init_session_state, remove_task

st.set_page_config(page_title="Задачи", page_icon="📝")

init_session_state()

st.title("📝 Управление задачами")

# Добавление задачи
task_input_form()

st.markdown("---")

# Список задач
st.subheader(f"Список задач ({len(st.session_state.tasks)})")

if st.session_state.tasks:
    display_tasks_table(st.session_state.tasks)
    
    # Удаление задачи
    with st.expander("🗑️ Удалить задачу"):
        task_options = {
            f"{t.description[:50]} (ID: {str(t.id)[:8]})": str(t.id)
            for t in st.session_state.tasks
        }
        selected = st.selectbox("Выберите задачу", list(task_options.keys()))
        if st.button("Удалить", type="primary"):
            remove_task(task_options[selected])
            st.rerun()
else:
    st.info("Добавьте задачи с помощью формы выше")
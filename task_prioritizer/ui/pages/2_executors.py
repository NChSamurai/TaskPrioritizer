import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from ui.components.forms import executor_input_form
from ui.components.utils import display_executors_table
from ui.state import init_session_state, remove_executor

st.set_page_config(page_title="Исполнители", page_icon="👤")

init_session_state()

st.title("👤 Управление исполнителями")

executor_input_form()

st.markdown("---")

st.subheader(f"Список исполнителей ({len(st.session_state.executors)})")

if st.session_state.executors:
    display_executors_table(st.session_state.executors)
    
    with st.expander("🗑️ Удалить исполнителя"):
        executor_options = {
            f"{e.name} (ID: {str(e.id)[:8]})": str(e.id)
            for e in st.session_state.executors
        }
        selected = st.selectbox("Выберите исполнителя", list(executor_options.keys()))
        if st.button("Удалить", type="primary"):
            remove_executor(executor_options[selected])
            st.rerun()
else:
    st.info("Добавьте исполнителей с помощью формы выше")
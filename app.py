"""Interfaz Streamlit del sorteo de ejercicios.

Muestra el ejercicio y las repeticiones del turno actual, con los botones
Next (siguiente turno) y Cancel (terminar la sesión). Al terminar o cancelar,
aparece el botón Reiniciar.

Ejecutar con: streamlit run app.py
"""

import streamlit as st

from workout_logic import WorkoutError, WorkoutSession, load_workout_table

# Estados posibles de la sesión que se guardan en st.session_state.
STATUS_READY = "listo"
STATUS_RUNNING = "en_curso"
STATUS_CANCELLED = "cancelada"
STATUS_FINISHED = "terminada"


def start_session():
    """Crea la sesión guardada en memoria la primera vez que se abre la app."""
    # Solo cargamos la tabla si todavía no existe la sesión en esta pestaña.
    if "session" in st.session_state:
        return
    try:
        table = load_workout_table()
    except WorkoutError as error:
        st.session_state.error = str(error)
        st.session_state.session = None
        return
    st.session_state.error = None
    st.session_state.session = WorkoutSession(table)
    st.session_state.current = None
    st.session_state.status = STATUS_READY


def handle_next():
    """Avanza un turno. La sesión termina en cuanto sale la última combinación."""
    session = st.session_state.session
    turn = session.next_turn()
    if turn is None:
        # Caso de respaldo: no debería pasar mientras el botón esté activo.
        st.session_state.status = STATUS_FINISHED
        st.session_state.current = None
        return
    st.session_state.current = turn
    # Si era la última combinación, el ejercicio se muestra y la sesión queda terminada.
    st.session_state.status = STATUS_FINISHED if session.is_finished else STATUS_RUNNING


def handle_cancel():
    """Termina la sesión antes de tiempo."""
    st.session_state.status = STATUS_CANCELLED
    st.session_state.current = None


def handle_reset():
    """Vuelve a poner todas las combinaciones disponibles y empieza de nuevo."""
    st.session_state.session.reset()
    st.session_state.current = None
    st.session_state.status = STATUS_READY


def show_turn(turn):
    """Muestra el ejercicio y las repeticiones del turno actual."""
    exercise, repetitions = turn
    # Usamos el mismo formato del diseño: "Vertical Push 8".
    st.header(f"{exercise.title()} {repetitions}")


def show_status_message(status, session):
    """Muestra un mensaje según el estado de la sesión."""
    if status == STATUS_READY:
        st.info("Pulsa Next para recibir tu primer ejercicio.")
    elif status == STATUS_CANCELLED:
        st.warning(f"Sesión cancelada después de {len(session.history)} turnos.")
    elif status == STATUS_FINISHED:
        st.success("¡Sesión completada! Ya salieron todas las combinaciones.")


def main():
    """Dibuja la pantalla completa de la app."""
    st.set_page_config(page_title="Prison Workout", page_icon="💪", layout="centered")
    st.title("Prison Workout")

    start_session()
    if st.session_state.error:
        # Mostramos el error claro, sin detalles internos.
        st.error(st.session_state.error)
        return

    session = st.session_state.session
    status = st.session_state.status
    current = st.session_state.current

    if current is not None:
        show_turn(current)
    show_status_message(status, session)
    # Total = lo que ya salió + lo que queda; así no depende de un número fijo.
    total = session.remaining_count + len(session.history)
    st.caption(f"Combinaciones restantes: {session.remaining_count} de {total}")

    # Los botones solo están activos mientras la sesión sigue en curso.
    active = status in (STATUS_READY, STATUS_RUNNING)
    col_next, col_cancel = st.columns(2)
    with col_next:
        st.button("Next", on_click=handle_next, disabled=not active,
                  use_container_width=True, key="btn_next")
    with col_cancel:
        st.button("Cancel", on_click=handle_cancel, disabled=not active,
                  use_container_width=True, key="btn_cancel")

    if not active:
        st.button("Reiniciar", on_click=handle_reset, key="btn_reset")


if __name__ == "__main__":
    main()

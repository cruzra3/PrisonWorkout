"""Interfaz Streamlit del sorteo de ejercicios.

Muestra el ejercicio y las repeticiones del turno actual, un factor ajustable
y el total a ejecutar (repeticiones x factor). Los botones Next (siguiente turno)
y Cancel (terminar la sesión) controlan el sorteo. Al terminar o cancelar,
aparece el botón Reiniciar.

Ejecutar con: streamlit run app.py
"""

import streamlit as st

from workout_logic import WorkoutError, WorkoutSession, load_workout_table, total_repetitions

# Límites del factor que el usuario puede elegir con el spinner.
FACTOR_MIN = 1
FACTOR_MAX = 10
FACTOR_DEFAULT = 1

# Estilo fijo del campo Factor: letra más grande.
# Streamlit crea la clase st-key-factor a partir de la clave "factor".
FACTOR_CSS = """
<style>
.st-key-factor input {
    font-size: 1.6rem;
    font-weight: 600;
}
</style>
"""

# Estados posibles de la sesión que se guardan en st.session_state.
STATUS_READY = "listo"
STATUS_RUNNING = "en_curso"
STATUS_CANCELLED = "cancelada"
STATUS_FINISHED = "terminada"


def start_session():
    """Crea la sesión guardada en memoria la primera vez que se abre la app."""
    # Solo cargamos la tabla si todavía no hay una sesión válida en esta pestaña.
    # Si la carga falló antes, se vuelve a intentar: así un arreglo del Excel se ve al recargar.
    if st.session_state.get("session") is not None:
        return
    try:
        table = load_workout_table()
        session = WorkoutSession(table)
    except WorkoutError as error:
        # Tabla ilegible o inviable: guardamos el mensaje para mostrarlo sin fallar.
        st.session_state.error = str(error)
        st.session_state.session = None
        return
    st.session_state.error = None
    st.session_state.session = session
    st.session_state.current = None
    st.session_state.status = STATUS_READY


def handle_next():
    """Avanza un turno. La sesión termina en cuanto sale la última combinación."""
    session = st.session_state.session
    try:
        turn = session.next_turn()
    except WorkoutError as error:
        # Mostramos el problema en pantalla en lugar de dejar que la app falle.
        st.session_state.turn_error = str(error)
        return
    st.session_state.turn_error = None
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
    """Muestra el ejercicio, la fila "repeticiones X factor" y el total del turno actual."""
    exercise, repetitions = turn
    # Tarjeta con borde: agrupa el ejercicio, la fila de repeticiones y el total.
    with st.container(border=True):
        st.header(exercise.title())
        # Fila: repeticiones, la X y el campo Factor a su derecha.
        # Columnas angostas y separación pequeña: reps, X y factor quedan juntos.
        col_reps, col_x, col_factor, _ = st.columns(
            [1.4, 0.5, 1.5, 1.6], gap="small", vertical_alignment="center"
        )
        with col_reps:
            # La palabra "reps" va a la derecha del número.
            st.markdown(f"## {repetitions} reps")
        with col_x:
            st.markdown("## X")
        with col_factor:
            factor = st.number_input(
                "Factor",
                min_value=FACTOR_MIN,
                max_value=FACTOR_MAX,
                value=FACTOR_DEFAULT,
                step=1,
                key="factor",
                help="Multiplica las repeticiones del turno para obtener el total a ejecutar.",
            )
        total = total_repetitions(repetitions, int(factor))
        # El total también lleva la palabra "reps" a la derecha del número.
        st.metric("Total a ejecutar", f"{total} reps")
        st.caption(f"{repetitions} repeticiones × factor {int(factor)} = {total}")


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

    # Estilo fijo de la app (no contiene datos del usuario).
    st.markdown(FACTOR_CSS, unsafe_allow_html=True)

    session = st.session_state.session
    status = st.session_state.status
    current = st.session_state.current

    # La tarjeta y el campo Factor aparecen solo cuando ya hay un turno sorteado (después del primer Next).
    if current is not None:
        show_turn(current)
    show_status_message(status, session)
    if st.session_state.get("turn_error"):
        st.error(st.session_state.turn_error)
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

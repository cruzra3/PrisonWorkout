"""Pruebas de la interfaz Streamlit usando AppTest, sin abrir el navegador.

Se ejecutan con: python3 -m unittest discover -s tests -t .
"""

import logging
import unittest
from pathlib import Path
from unittest import mock

from streamlit.testing.v1 import AppTest

from workout_logic import WorkoutError

# Silenciamos los avisos de Streamlit que aparecen al probar sin navegador.
logging.getLogger("streamlit").setLevel(logging.ERROR)

# Ruta absoluta de la app, para que las pruebas funcionen desde cualquier carpeta.
APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
EXERCISES_TITLES = [
    "Vertical Push",
    "Vertical Pull",
    "Horizontal Push",
    "Horizontal Pull",
    "Hinge",
    "Squat",
    "Abs",
]


def start_app():
    """Abre la app de prueba y la deja lista para usarse."""
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.run()
    return at


def click(at, key):
    """Pulsa un botón por su clave y vuelve a dibujar la app."""
    at.button(key=key).click()
    at.run()
    return at


def current_reps(at):
    """Devuelve el número de repeticiones del turno (la celda grande, por ejemplo "## 4")."""
    # El texto tiene la forma "## 4 reps"; tomamos solo el número.
    values = [m.value for m in at.markdown if m.value.startswith("## ") and m.value.endswith(" reps")]
    return int(values[0][3:-len(" reps")])


def counter_text(at):
    """Devuelve el texto del contador "X de Y", sin depender de su posición."""
    return next(c.value for c in at.caption if " de " in c.value)


class SessionErrorTests(unittest.TestCase):
    """Pruebas de que un error de la sesión se muestra sin romper la app."""

    def test_turn_error_is_shown_without_crashing(self):
        # Simulamos una sesión que falla al sortear: la app debe mostrar el mensaje claro.
        at = start_app()

        class BrokenSession:
            history = []
            remaining_count = 5
            is_finished = False

            def next_turn(self):
                raise WorkoutError("Fallo de prueba controlado.")

            def reset(self):
                pass

        at.session_state["session"] = BrokenSession()
        click(at, "btn_next")
        self.assertEqual(len(at.exception), 0)
        self.assertIn("Fallo de prueba controlado.", at.error[0].value)
        self.assertFalse(at.button(key="btn_next").disabled)

    def test_unfeasible_table_shows_clear_error_at_startup(self):
        # Tabla donde Abs solo tiene 2 repeticiones: no se puede sortear sin repetir Abs seguido.
        # La app debe mostrar el mensaje claro, sin excepción ni traceback en pantalla.
        unfeasible = {"Abs": [1, 2]}
        with mock.patch("workout_logic.load_workout_table", return_value=unfeasible):
            at = start_app()
        self.assertEqual(len(at.exception), 0)
        self.assertIn("no permite sortear", at.error[0].value)
        self.assertEqual(len(at.button), 0)

    def test_failed_start_is_retried_after_table_is_fixed(self):
        # Si la tabla estaba mal, al corregirla y volver a cargar la app debe funcionar sin reiniciar el servidor.
        with mock.patch("workout_logic.load_workout_table", return_value={"Abs": [1, 2]}):
            at = start_app()
        self.assertIn("no permite sortear", at.error[0].value)
        with mock.patch("workout_logic.load_workout_table", return_value={"Hinge": [1, 2], "Squat": [1, 2]}):
            at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.error), 0)
        self.assertFalse(at.button(key="btn_next").disabled)


class AppStartTests(unittest.TestCase):
    """Pruebas de la pantalla al abrir la app."""

    def test_app_starts_without_exceptions(self):
        # La app debe arrancar sin errores de Python en pantalla.
        at = start_app()
        self.assertEqual(len(at.exception), 0)

    def test_initial_screen_has_next_and_cancel_enabled(self):
        # Al empezar, Next y Cancel deben estar activos y no debe haber reinicio.
        at = start_app()
        self.assertFalse(at.button(key="btn_next").disabled)
        self.assertFalse(at.button(key="btn_cancel").disabled)
        self.assertEqual(len(at.button), 2)
        self.assertIn("Pulsa Next", at.info[0].value)

    def test_initial_caption_shows_70_combinations(self):
        # Antes de sortear, el contador debe mostrar las 70 combinaciones de la tabla.
        at = start_app()
        self.assertIn("70 de 70", counter_text(at))


class TurnTests(unittest.TestCase):
    """Pruebas de los turnos al pulsar Next."""

    def test_next_shows_exercise_and_repetitions(self):
        # La tarjeta debe mostrar un ejercicio de la tabla y un número de repeticiones de 1 a 10.
        at = click(start_app(), "btn_next")
        self.assertIn(at.header[0].value, EXERCISES_TITLES)
        self.assertTrue(1 <= current_reps(at) <= 10)
        self.assertIn("## X", [m.value for m in at.markdown])

    def test_next_reduces_remaining_count(self):
        # Cada Next debe gastar una combinación del contador.
        at = click(start_app(), "btn_next")
        self.assertIn("69 de 70", counter_text(at))

    def test_full_session_finishes_on_last_turn_and_disables_buttons(self):
        # El turno 70 es el último: la sesión termina ahí mismo, sin un clic extra.
        at = start_app()
        for _ in range(70):
            click(at, "btn_next")
        self.assertIn("completada", at.success[0].value)
        self.assertIn("0 de 70", counter_text(at))
        self.assertEqual(len(at.header), 1)
        self.assertTrue(at.button(key="btn_next").disabled)
        self.assertTrue(at.button(key="btn_cancel").disabled)
        self.assertIsNotNone(at.button(key="btn_reset"))


class FactorTests(unittest.TestCase):
    """Pruebas del spinner de factor y del total a ejecutar."""

    def test_factor_spinner_is_hidden_before_first_next(self):
        # Al abrir la app no se muestra el spinner; aparece solo después del primer Next.
        at = start_app()
        self.assertEqual(len(at.number_input), 0)
        click(at, "btn_next")
        self.assertEqual(len(at.number_input), 1)

    def test_default_factor_is_one_and_total_equals_repetitions(self):
        # Con factor 1 (valor inicial), el total es igual a las repeticiones.
        at = click(start_app(), "btn_next")
        self.assertEqual(at.number_input(key="factor").value, 1)
        reps = current_reps(at)
        self.assertEqual(at.metric[0].value, f"{reps} reps")

    def test_total_is_repetitions_times_factor(self):
        # Ejemplo pedido: factor 2 con 4 repeticiones da un total de 8.
        at = click(start_app(), "btn_next")
        at.number_input(key="factor").set_value(2).run()
        reps = current_reps(at)
        self.assertEqual(at.metric[0].value, f"{reps * 2} reps")
        self.assertEqual(at.caption[0].value, f"{reps} repeticiones × factor 2 = {reps * 2}")

    def test_factor_is_kept_on_next_turn(self):
        # El factor elegido no se borra al pedir el siguiente turno.
        at = click(start_app(), "btn_next")
        at.number_input(key="factor").set_value(3).run()
        click(at, "btn_next")
        self.assertEqual(at.number_input(key="factor").value, 3)
        reps = current_reps(at)
        self.assertEqual(at.metric[0].value, f"{reps * 3} reps")

    def test_factor_limits_are_enforced(self):
        # El spinner tiene límites: el valor no puede salir de 1 a 10.
        at = click(start_app(), "btn_next")
        self.assertEqual(at.number_input(key="factor").min, 1)
        self.assertEqual(at.number_input(key="factor").max, 10)


class CancelAndResetTests(unittest.TestCase):
    """Pruebas de Cancel y del botón de reinicio."""

    def test_cancel_ends_session_and_shows_reset(self):
        # Cancel termina la sesión, muestra un aviso y ofrece reiniciar.
        at = click(start_app(), "btn_next")
        click(at, "btn_cancel")
        self.assertIn("cancelada", at.warning[0].value)
        self.assertTrue(at.button(key="btn_next").disabled)
        self.assertIsNotNone(at.button(key="btn_reset"))

    def test_reset_after_cancel_restores_all_combinations(self):
        # Reiniciar después de cancelar deja todas las combinaciones disponibles.
        at = click(start_app(), "btn_next")
        click(at, "btn_cancel")
        click(at, "btn_reset")
        self.assertIn("70 de 70", counter_text(at))
        self.assertFalse(at.button(key="btn_next").disabled)
        self.assertFalse(at.button(key="btn_cancel").disabled)

    def test_reset_after_finish_starts_new_session(self):
        # Reiniciar después de terminar permite una sesión nueva completa.
        at = start_app()
        for _ in range(70):
            click(at, "btn_next")
        click(at, "btn_reset")
        self.assertIn("70 de 70", counter_text(at))
        click(at, "btn_next")
        self.assertIn("69 de 70", counter_text(at))


if __name__ == "__main__":
    unittest.main()

"""Pruebas de la interfaz Streamlit usando AppTest, sin abrir el navegador.

Se ejecutan con: python3 -m unittest discover -s tests -t .
"""

import logging
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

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
        self.assertIn("70 de 70", at.caption[0].value)


class TurnTests(unittest.TestCase):
    """Pruebas de los turnos al pulsar Next."""

    def test_next_shows_exercise_and_repetitions(self):
        # El título debe mostrar un ejercicio de la tabla y un número de repeticiones.
        at = click(start_app(), "btn_next")
        title = at.header[0].value
        exercise, _, reps = title.rpartition(" ")
        self.assertIn(exercise, EXERCISES_TITLES)
        self.assertTrue(1 <= int(reps) <= 10)

    def test_next_reduces_remaining_count(self):
        # Cada Next debe gastar una combinación del contador.
        at = click(start_app(), "btn_next")
        self.assertIn("69 de 70", at.caption[0].value)

    def test_full_session_finishes_on_last_turn_and_disables_buttons(self):
        # El turno 70 es el último: la sesión termina ahí mismo, sin un clic extra.
        at = start_app()
        for _ in range(70):
            click(at, "btn_next")
        self.assertIn("completada", at.success[0].value)
        self.assertIn("0 de 70", at.caption[0].value)
        self.assertEqual(len(at.header), 1)
        self.assertTrue(at.button(key="btn_next").disabled)
        self.assertTrue(at.button(key="btn_cancel").disabled)
        self.assertIsNotNone(at.button(key="btn_reset"))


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
        self.assertIn("70 de 70", at.caption[0].value)
        self.assertFalse(at.button(key="btn_next").disabled)
        self.assertFalse(at.button(key="btn_cancel").disabled)

    def test_reset_after_finish_starts_new_session(self):
        # Reiniciar después de terminar permite una sesión nueva completa.
        at = start_app()
        for _ in range(70):
            click(at, "btn_next")
        click(at, "btn_reset")
        self.assertIn("70 de 70", at.caption[0].value)
        click(at, "btn_next")
        self.assertIn("69 de 70", at.caption[0].value)


if __name__ == "__main__":
    unittest.main()

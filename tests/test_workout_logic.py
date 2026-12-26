"""Pruebas automáticas de la lógica del sorteo.

Se ejecutan con: python3 -m unittest discover -s tests -t .
"""

import random
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from workout_logic import TABLE_PATH, WorkoutError, WorkoutSession, load_workout_table

# Ejercicios esperados en la tabla real, en el mismo orden que el archivo.
EXPECTED_EXERCISES = [
    "Vertical push",
    "Vertical pull",
    "Horizontal push",
    "Horizontal pull",
    "Hinge",
    "Squat",
    "Abs",
]


def make_xlsx(directory, rows):
    """Crea un archivo de Excel de prueba con las filas indicadas."""
    # Creamos un libro nuevo y escribimos cada fila en la hoja principal.
    path = Path(directory) / "tabla_prueba.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    workbook.save(path)
    return path


class LoadWorkoutTableTests(unittest.TestCase):
    """Pruebas de lectura de la tabla de ejercicios."""

    def test_real_table_has_seven_exercises_with_ten_repetitions(self):
        # La tabla real debe tener 7 ejercicios y de 1 a 10 repeticiones en cada uno.
        table = load_workout_table(TABLE_PATH)
        self.assertEqual(list(table.keys()), EXPECTED_EXERCISES)
        for exercise in EXPECTED_EXERCISES:
            self.assertEqual(sorted(table[exercise]), list(range(1, 11)))

    def test_missing_file_raises_clear_error(self):
        # Un archivo que no existe debe dar un error claro, sin detalles internos.
        with self.assertRaises(WorkoutError) as context:
            load_workout_table(Path("no_existe.xlsx"))
        self.assertIn("No se encontró", str(context.exception))

    def test_invalid_repetition_value_raises_error(self):
        # Una repetición con texto no válido debe rechazarse.
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [["Squat", "abc", 2]])
            with self.assertRaises(WorkoutError):
                load_workout_table(path)

    def test_empty_table_raises_error(self):
        # Una tabla sin filas de ejercicios no sirve para la sesión.
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [])
            with self.assertRaises(WorkoutError):
                load_workout_table(path)


class WorkoutSessionTests(unittest.TestCase):
    """Pruebas del sorteo y de la memoria de la sesión."""

    def setUp(self):
        # Usamos una tabla pequeña y una semilla fija para que las pruebas sean repetibles.
        self.small_table = {"Hinge": [1, 2, 3, 4, 5], "Squat": [1, 2]}

    def test_full_real_session_covers_all_70_combinations_once(self):
        # Una sesión completa debe dar 70 turnos sin repetir ninguna pareja.
        table = load_workout_table(TABLE_PATH)
        session = WorkoutSession(table, rng=random.Random(1))
        turns = []
        while (turn := session.next_turn()) is not None:
            turns.append(turn)

        self.assertEqual(len(turns), 70)
        self.assertEqual(len(set(turns)), 70)
        expected = {(name, reps) for name in EXPECTED_EXERCISES for reps in range(1, 11)}
        self.assertEqual(set(turns), expected)
        self.assertTrue(session.is_finished)

    def test_used_repetition_never_comes_back_for_same_exercise(self):
        # Ejemplo del enunciado: si sale Hinge con 4, Hinge nunca vuelve a salir con 4.
        session = WorkoutSession(self.small_table, rng=random.Random(7))
        while (turn := session.next_turn()) is not None:
            exercise, reps = turn
            if exercise == "Hinge" and reps == 4:
                break
        self.assertIsNotNone(turn)
        later = []
        while (turn := session.next_turn()) is not None:
            later.append(turn)
        self.assertNotIn(("Hinge", 4), later)

    def test_same_exercise_can_repeat_with_different_repetitions(self):
        # Un ejercicio puede salir varias veces, siempre con repeticiones distintas.
        session = WorkoutSession(self.small_table, rng=random.Random(3))
        turns = []
        while (turn := session.next_turn()) is not None:
            turns.append(turn)
        hinge_reps = [reps for name, reps in turns if name == "Hinge"]
        self.assertEqual(len(hinge_reps), 5)
        self.assertEqual(len(set(hinge_reps)), 5)

    def test_exercise_is_chosen_at_random(self):
        # Con una semilla fija, el primer ejercicio no siempre es el mismo en todas las sesiones.
        firsts = set()
        for seed in range(20):
            session = WorkoutSession(self.small_table, rng=random.Random(seed))
            firsts.add(session.next_turn()[0])
        self.assertEqual(firsts, {"Hinge", "Squat"})

    def test_next_turn_returns_none_when_finished(self):
        # Al agotarse todas las combinaciones, next_turn regresa None.
        session = WorkoutSession({"Abs": [1]}, rng=random.Random(0))
        self.assertEqual(session.next_turn(), ("Abs", 1))
        self.assertIsNone(session.next_turn())
        self.assertTrue(session.is_finished)

    def test_reset_makes_all_combinations_available_again(self):
        # Reiniciar la sesión vuelve a dejar disponibles todas las combinaciones.
        session = WorkoutSession(self.small_table, rng=random.Random(5))
        while session.next_turn() is not None:
            pass
        session.reset()
        self.assertEqual(session.remaining_count, 7)
        self.assertEqual(session.history, [])
        self.assertFalse(session.is_finished)

    def test_history_records_turns_in_order(self):
        # El historial guarda cada turno en el orden en que salió.
        session = WorkoutSession(self.small_table, rng=random.Random(9))
        first = session.next_turn()
        second = session.next_turn()
        self.assertEqual(session.history, [first, second])


if __name__ == "__main__":
    unittest.main()

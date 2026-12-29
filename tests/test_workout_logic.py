"""Pruebas automáticas de la lógica del sorteo.

Se ejecutan con: python3 -m unittest discover -s tests -t .
"""

import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from openpyxl import Workbook

from workout_logic import (
    TABLE_PATH,
    WorkoutError,
    WorkoutSession,
    can_finish,
    load_workout_table,
    total_repetitions,
)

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

    def test_duplicate_repetitions_in_a_row_count_once(self):
        # Si una fila trae el mismo número dos veces, solo cuenta una vez.
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [["Abs", 1, 1, 2]])
            self.assertEqual(load_workout_table(path), {"Abs": [1, 2]})

    def test_blank_cells_are_skipped(self):
        # Una celda vacía o con solo espacios no es una repetición: se ignora, no da error.
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [["Abs", 1, "   ", 2]])
            self.assertEqual(load_workout_table(path), {"Abs": [1, 2]})

    def test_duplicate_exercise_name_is_rejected(self):
        # Dos filas con el mismo ejercicio no deben sobrescribirse en silencio (sin distinguir mayúsculas).
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [["Squat", 1], ["squat", 2]])
            with self.assertRaises(WorkoutError) as context:
                load_workout_table(path)
            self.assertIn("más de una vez", str(context.exception))

    def test_data_beyond_column_k_is_rejected(self):
        # Una repetición en la columna L no se puede usar: debe avisarse, no ignorarse.
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [["Squat"] + list(range(1, 11)) + [11]])
            with self.assertRaises(WorkoutError) as context:
                load_workout_table(path)
            self.assertIn("columnas B a K", str(context.exception))

    def test_session_ignores_duplicate_repetitions(self):
        # La sesión no se confunde con duplicados: 3 combinaciones únicas, 3 turnos.
        session = WorkoutSession({"A": [1, 1, 2], "B": [1, 2, 3]}, rng=random.Random(0))
        turns = []
        while (turn := session.next_turn()) is not None:
            turns.append(turn)
        self.assertEqual(len(turns), 5)
        self.assertEqual(session.remaining_count, 0)

    def test_single_exercise_with_duplicates_gives_one_turn(self):
        # {"Abs": [1, 1]} tiene una sola combinación real: un turno y luego se termina.
        session = WorkoutSession({"Abs": [1, 1]}, rng=random.Random(0))
        self.assertEqual(session.next_turn(), ("Abs", 1))
        self.assertIsNone(session.next_turn())
        self.assertTrue(session.is_finished)

    def test_empty_table_raises_error(self):
        # Una tabla sin filas de ejercicios no sirve para la sesión.
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [])
            with self.assertRaises(WorkoutError):
                load_workout_table(path)

    def test_repetition_above_ten_is_rejected(self):
        # Solo se permiten repeticiones de 1 a 10; 11 o más debe dar error claro.
        with tempfile.TemporaryDirectory() as directory:
            path = make_xlsx(directory, [["Abs", 1, 11]])
            with self.assertRaises(WorkoutError) as context:
                load_workout_table(path)
            self.assertIn("de 1 a 10", str(context.exception))

    def test_read_error_while_reading_rows_gives_generic_message(self):
        # Si la lectura falla a mitad del archivo, el usuario ve un mensaje general, sin el detalle interno.
        broken_sheet = mock.Mock()
        broken_sheet.iter_rows.side_effect = RuntimeError("detalle interno de la librería")
        broken_book = mock.Mock()
        broken_book.worksheets = [broken_sheet]
        with mock.patch("workout_logic.load_workbook", return_value=broken_book):
            with tempfile.TemporaryDirectory() as directory:
                path = make_xlsx(directory, [["Abs", 1]])
                with self.assertRaises(WorkoutError) as context:
                    load_workout_table(path)
        self.assertIn("No se pudo leer", str(context.exception))
        self.assertNotIn("detalle interno", str(context.exception))
        broken_book.close.assert_called_once()


def brute_force_can_finish(counts, last_exercise):
    """Versión lenta y segura: prueba todas las secuencias posibles para comparar."""
    if sum(counts.values()) == 0:
        return True
    for name, count in counts.items():
        if count > 0 and name != last_exercise:
            smaller = dict(counts)
            smaller[name] -= 1
            if brute_force_can_finish(smaller, name):
                return True
    return False


class TotalRepetitionsTests(unittest.TestCase):
    """Pruebas del cálculo del total: repeticiones x factor."""

    def test_example_from_request(self):
        # Ejemplo pedido: factor 2 y 4 repeticiones dan 8.
        self.assertEqual(total_repetitions(4, 2), 8)

    def test_factor_one_keeps_repetitions(self):
        # Con factor 1 el total es igual a las repeticiones.
        self.assertEqual(total_repetitions(7, 1), 7)

    def test_invalid_factor_raises_error(self):
        # Factor 0, negativo, decimal, texto o booleano deben rechazarse.
        for bad in [0, -1, 2.5, "2", True]:
            with self.assertRaises(WorkoutError, msg=repr(bad)):
                total_repetitions(4, bad)


class CanFinishTests(unittest.TestCase):
    """Pruebas de la regla que evita atascarse sin poder terminar la sesión."""

    def test_formula_matches_brute_force_on_small_cases(self):
        # Comparamos la fórmula con la fuerza bruta en todos los casos pequeños.
        for a in range(4):
            for b in range(4):
                for c in range(4):
                    counts = {"A": a, "B": b, "C": c}
                    for last in [None, "A", "B", "C"]:
                        expected = brute_force_can_finish(counts, last)
                        self.assertEqual(can_finish(counts, last), expected,
                                         f"counts={counts} last={last}")

    def test_random_sessions_on_small_tables_never_get_stuck(self):
        # Tablas pequeñas al azar: si la regla dice que se puede, la sesión llega al final.
        rng = random.Random(42)
        for _ in range(200):
            table = {f"E{i}": list(range(1, rng.randint(1, 4) + 1)) for i in range(rng.randint(1, 3))}
            if not can_finish({k: len(v) for k, v in table.items()}, None):
                continue
            session = WorkoutSession(table, rng=random.Random(rng.random()))
            names = []
            while (turn := session.next_turn()) is not None:
                names.append(turn[0])
            self.assertEqual(len(names), sum(len(v) for v in table.values()))
            for previous, current in zip(names, names[1:]):
                self.assertNotEqual(previous, current)


class WorkoutSessionTests(unittest.TestCase):
    """Pruebas del sorteo y de la memoria de la sesión."""

    def setUp(self):
        # Usamos una tabla pequeña y factible (ningún ejercicio ocupa más de la mitad).
        self.small_table = {"Hinge": [1, 2, 3, 4], "Squat": [1, 2, 3, 4]}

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
        # Ejemplo del enunciado: Hinge con 4 solo puede salir una vez en toda la sesión.
        session = WorkoutSession(self.small_table, rng=random.Random(7))
        turns = []
        while (turn := session.next_turn()) is not None:
            turns.append(turn)
        self.assertEqual(turns.count(("Hinge", 4)), 1)

    def test_same_exercise_can_repeat_with_different_repetitions(self):
        # Un ejercicio puede salir varias veces, siempre con repeticiones distintas.
        session = WorkoutSession(self.small_table, rng=random.Random(3))
        turns = []
        while (turn := session.next_turn()) is not None:
            turns.append(turn)
        hinge_reps = [reps for name, reps in turns if name == "Hinge"]
        self.assertEqual(len(hinge_reps), 4)
        self.assertEqual(len(set(hinge_reps)), 4)

    def test_same_exercise_never_appears_on_consecutive_turns(self):
        # Caso reportado: después de Abs 1, el siguiente turno nunca puede ser Abs.
        for seed in range(30):
            session = WorkoutSession(self.small_table, rng=random.Random(seed))
            names = []
            while (turn := session.next_turn()) is not None:
                names.append(turn[0])
            for previous, current in zip(names, names[1:]):
                self.assertNotEqual(previous, current, f"seed={seed}")

    def test_real_table_never_repeats_exercise_in_a_row(self):
        # Con la tabla real, ninguna sesión completa repite un ejercicio seguido ni se atasca.
        table = load_workout_table(TABLE_PATH)
        for seed in range(30):
            session = WorkoutSession(table, rng=random.Random(seed))
            turns = []
            while (turn := session.next_turn()) is not None:
                turns.append(turn)
            self.assertEqual(len(turns), 70, f"seed={seed}")
            for previous, current in zip(turns, turns[1:]):
                self.assertNotEqual(previous[0], current[0], f"seed={seed}")

    def test_table_that_cannot_avoid_consecutive_exercise_is_rejected(self):
        # Abs con 2 repeticiones no puede sortearse sin repetir Abs seguido: se rechaza al iniciar.
        with self.assertRaises(WorkoutError):
            WorkoutSession({"Abs": [1, 2]})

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
        self.assertEqual(session.remaining_count, 8)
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

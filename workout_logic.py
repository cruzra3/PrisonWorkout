"""Lógica del sorteo de ejercicios y repeticiones, sin interfaz gráfica.

Lee la tabla de ejercicios desde el archivo de Excel y lleva en memoria
qué repeticiones ya salieron para cada ejercicio durante la sesión.
"""

import random
from pathlib import Path

from openpyxl import load_workbook

# Ruta del archivo de la tabla, junto a este programa.
TABLE_PATH = Path(__file__).resolve().parent / "PrisonWorkouts.xlsx"


class WorkoutError(Exception):
    """Error controlado con un mensaje claro para el usuario."""


def _to_repetitions(value):
    """Convierte una celda de la tabla en un número entero de repeticiones."""
    # Las celdas pueden venir como texto ("4") o como número (4).
    try:
        number = float(str(value).strip())
    except ValueError:
        raise WorkoutError(f"Valor de repeticiones no válido: {value!r}")
    # Solo aceptamos números enteros positivos.
    if not number.is_integer() or number < 1:
        raise WorkoutError(f"Las repeticiones deben ser enteros positivos: {value!r}")
    return int(number)


def load_workout_table(path=TABLE_PATH):
    """Lee la tabla y regresa un diccionario: ejercicio -> lista de repeticiones."""
    # Revisamos que el archivo exista antes de abrirlo.
    if not Path(path).is_file():
        raise WorkoutError(f"No se encontró la tabla de ejercicios: {Path(path).name}")

    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except Exception:
        raise WorkoutError("No se pudo abrir la tabla de ejercicios.")

    table = {}
    try:
        sheet = workbook.worksheets[0]
        # Cada fila es un ejercicio: la columna A tiene el nombre y B a K las repeticiones.
        for row in sheet.iter_rows(values_only=True):
            exercise = row[0]
            if exercise is None or str(exercise).strip() == "":
                continue
            # Columnas B a K: cada celda con valor es una repetición disponible.
            repetitions = [_to_repetitions(cell) for cell in row[1:11] if cell is not None]
            if not repetitions:
                raise WorkoutError(f"El ejercicio '{exercise}' no tiene repeticiones.")
            table[str(exercise).strip()] = repetitions
    finally:
        workbook.close()

    if not table:
        raise WorkoutError("La tabla de ejercicios está vacía.")
    return table


class WorkoutSession:
    """Una sesión de sorteo que no repite la misma pareja ejercicio + repeticiones."""

    def __init__(self, table, rng=None):
        # Guardamos una copia de la tabla completa para poder reiniciar.
        self._table = {name: list(reps) for name, reps in table.items()}
        # Generador de números aleatorios; se puede pasar uno fijo para las pruebas.
        self._rng = rng or random.Random()
        self._reset_state()

    def _reset_state(self):
        """Regresa la sesión al inicio, con todas las combinaciones disponibles."""
        # Para cada ejercicio, guardamos las repeticiones que aún no han salido.
        self._remaining = {name: set(reps) for name, reps in self._table.items()}
        self._history = []

    def next_turn(self):
        """Regresa (ejercicio, repeticiones) para el siguiente turno, o None si se acabó."""
        # Solo podemos elegir ejercicios que todavía tengan repeticiones libres.
        available = [name for name, reps in self._remaining.items() if reps]
        if not available:
            return None

        # Elegimos el ejercicio al azar y después una repetición libre de ese ejercicio.
        exercise = self._rng.choice(sorted(available))
        repetitions = self._rng.choice(sorted(self._remaining[exercise]))

        # Marcamos la combinación como usada para que no vuelva a salir.
        self._remaining[exercise].remove(repetitions)
        self._history.append((exercise, repetitions))
        return exercise, repetitions

    def reset(self):
        """Reinicia la sesión; todas las combinaciones vuelven a estar disponibles."""
        self._reset_state()

    @property
    def history(self):
        """Lista de turnos ya sorteados, en orden."""
        return list(self._history)

    @property
    def remaining_count(self):
        """Número de combinaciones que todavía no han salido."""
        return sum(len(reps) for reps in self._remaining.values())

    @property
    def is_finished(self):
        """True cuando ya no quedan combinaciones por sortear."""
        return self.remaining_count == 0

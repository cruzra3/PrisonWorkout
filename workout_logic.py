"""Lógica del sorteo de ejercicios y repeticiones, sin interfaz gráfica.

Lee la tabla de ejercicios desde el archivo de Excel y lleva en memoria
qué repeticiones ya salieron para cada ejercicio durante la sesión.
"""

import random
from pathlib import Path

from openpyxl import load_workbook

# Ruta del archivo de la tabla, junto a este programa.
TABLE_PATH = Path(__file__).resolve().parent / "PrisonWorkouts.xlsx"
# Rango permitido de repeticiones en la tabla: de 1 a 10.
REPS_MAX = 10


class WorkoutError(Exception):
    """Error controlado con un mensaje claro para el usuario."""


def _to_repetitions(value):
    """Convierte una celda de la tabla en un número entero de repeticiones."""
    # Las celdas pueden venir como texto ("4") o como número (4).
    try:
        number = float(str(value).strip())
    except ValueError:
        raise WorkoutError(f"Valor de repeticiones no válido: {value!r}")
    # Solo aceptamos números enteros entre 1 y REPS_MAX.
    if not number.is_integer() or not 1 <= number <= REPS_MAX:
        raise WorkoutError(f"Las repeticiones deben ser enteros de 1 a {REPS_MAX}: {value!r}")
    return int(number)


def _has_value(cell):
    """True si la celda tiene algo escrito (una celda vacía o solo con espacios no cuenta)."""
    return cell is not None and str(cell).strip() != ""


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
    # Nombres ya leídos, sin distinguir mayúsculas: "Squat" y "squat" son el mismo ejercicio.
    seen_names = set()
    try:
        sheet = workbook.worksheets[0]
        # Cada fila es un ejercicio: la columna A tiene el nombre y B a K las repeticiones.
        for row in sheet.iter_rows(values_only=True):
            exercise = row[0]
            if not _has_value(exercise):
                continue
            name = str(exercise).strip()
            if name.casefold() in seen_names:
                raise WorkoutError(f"El ejercicio '{name}' aparece más de una vez en la tabla.")
            seen_names.add(name.casefold())
            # Una celda con datos fuera de B a K no se puede usar; avisamos en vez de ignorarla.
            if any(_has_value(cell) for cell in row[11:]):
                raise WorkoutError(f"El ejercicio '{name}' tiene datos fuera de las columnas B a K.")
            # Columnas B a K: cada celda con valor es una repetición disponible.
            repetitions = [_to_repetitions(cell) for cell in row[1:11] if _has_value(cell)]
            if not repetitions:
                raise WorkoutError(f"El ejercicio '{name}' no tiene repeticiones.")
            # Un mismo número repetido en la fila cuenta una sola vez.
            table[name] = sorted(set(repetitions))
    except WorkoutError:
        raise
    except Exception:
        # Un archivo dañado a mitad de lectura: no mostramos el detalle interno de la librería.
        raise WorkoutError("No se pudo leer la tabla de ejercicios. Revisa el archivo.") from None
    finally:
        workbook.close()

    if not table:
        raise WorkoutError("La tabla de ejercicios está vacía.")
    return table


def can_finish(counts, last_exercise):
    """Dice si quedan turnos posibles sin repetir ejercicios seguidos.

    counts: ejercicio -> cuántas repeticiones libres le quedan.
    last_exercise: ejercicio del turno anterior (o None si es el primer turno).
    """
    total = sum(counts.values())
    if last_exercise is None:
        # Sin turno anterior: ningún ejercicio puede ocupar más de la mitad (redondeada arriba).
        return all(count <= (total + 1) // 2 for count in counts.values())
    if total == 0:
        return True

    # Contamos el turno anterior como si fuera un turno más al inicio de la secuencia.
    length = total + 1
    for name, count in counts.items():
        adjusted = count + (1 if name == last_exercise else 0)
        # El ejercicio anterior puede ocupar la primera posición; los demás no.
        limit = (length + 1) // 2 if name == last_exercise else length // 2
        if adjusted > limit:
            return False
    return True


def total_repetitions(repetitions, factor):
    """Calcula el total a ejecutar: repeticiones multiplicadas por el factor (4 x 2 = 8)."""
    # El factor debe ser un entero de al menos 1; un valor 0 o negativo no tiene sentido aquí.
    if isinstance(factor, bool) or not isinstance(factor, int) or factor < 1:
        raise WorkoutError("El factor debe ser un número entero de al menos 1.")
    return repetitions * factor


class WorkoutSession:
    """Una sesión de sorteo que no repite la misma pareja ejercicio + repeticiones."""

    def __init__(self, table, rng=None):
        # Guardamos una copia de la tabla completa para poder reiniciar.
        # Cada repetición cuenta una sola vez, aunque venga duplicada en la tabla.
        self._table = {name: sorted(set(reps)) for name, reps in table.items()}
        # Generador de números aleatorios; se puede pasar uno fijo para las pruebas.
        self._rng = rng or random.Random()
        # Si la tabla no permite terminar sin repetir ejercicios seguidos, no se puede sortear.
        if not can_finish(self._counts_from(self._table), None):
            raise WorkoutError("La tabla no permite sortear sin repetir un ejercicio seguido.")
        self._reset_state()

    @staticmethod
    def _counts_from(table):
        """Cuenta cuántas repeticiones libres tiene cada ejercicio."""
        return {name: len(reps) for name, reps in table.items()}

    def _reset_state(self):
        """Regresa la sesión al inicio, con todas las combinaciones disponibles."""
        # Para cada ejercicio, guardamos las repeticiones que aún no han salido.
        self._remaining = {name: set(reps) for name, reps in self._table.items()}
        self._history = []
        self._last_exercise = None

    def next_turn(self):
        """Regresa (ejercicio, repeticiones) para el siguiente turno, o None si se acabó."""
        # Solo podemos elegir ejercicios con repeticiones libres, distintos al del turno anterior.
        # Además, la elección debe dejar una forma válida de terminar la sesión.
        candidates = [
            name for name, reps in self._remaining.items()
            if reps and self._can_choose(name)
        ]
        if not candidates:
            if self.is_finished:
                return None
            raise WorkoutError("No se pudo sortear sin repetir un ejercicio seguido.")

        # Elegimos el ejercicio al azar y después una repetición libre de ese ejercicio.
        exercise = self._rng.choice(sorted(candidates))
        repetitions = self._rng.choice(sorted(self._remaining[exercise]))

        # Marcamos la combinación como usada para que no vuelva a salir.
        self._remaining[exercise].remove(repetitions)
        self._history.append((exercise, repetitions))
        self._last_exercise = exercise
        return exercise, repetitions

    def _can_choose(self, name):
        """True si el ejercicio puede salir ahora sin romper las reglas de la sesión."""
        # No puede ser el mismo ejercicio del turno anterior.
        if name == self._last_exercise:
            return False
        # Simulamos la elección: una repetición menos de ese ejercicio.
        counts = self._counts_from(self._remaining)
        counts[name] -= 1
        return can_finish(counts, name)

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

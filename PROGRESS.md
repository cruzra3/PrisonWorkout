# Registro de progreso

## Tarea 0: Revisión inicial y plan

**Tarea y estado:** Completada (plan aprobado por el usuario).

**Estado del proyecto al inicio (verificado):**
- Existían: `PROJECT.md`, `PrisonWorkoutUI.png`, `PrisonWorkouts.xlsx`, `INSTRUCTIONS.md`, `AGENTS.md`, `CLAUDE.md`, `README.md`, `.gitignore`.
- No existía: código fuente, `requirements.txt`, pruebas ni repositorio Git.

**Datos de la tabla (`PrisonWorkouts.xlsx`, hoja `Sheet1`, leída y verificada):**
- Columna A (7 ejercicios): Vertical push, Vertical pull, Horizontal push, Horizontal pull, Hinge, Squat, Abs.
- Columnas B a K: repeticiones 1 a 10 en cada fila.
- Total: 7 × 10 = 70 combinaciones, igual a los 70 turnos de `PROJECT.md`.
- El nombre del archivo es `.xlsx`, aunque el usuario lo mencionó como `.xls`.

**Plan de trabajo (propuesta):**
- Objetivo: entregar una app Streamlit que sortee ejercicios y repeticiones sin repetir combinaciones (ejercicio + repeticiones) durante la sesión.
- Tecnologías propuestas: Python y Streamlit. Sin SQLite: la app no necesita guardar datos entre sesiones (ver decisión 5).
- Propuesta de tareas (mínimo número posible):
  - Tarea 1: lógica de sorteo y pruebas automáticas, sin interfaz (`workout_logic.py`, `tests/test_workout_logic.py`).
  - Tarea 2: interfaz Streamlit según `PrisonWorkoutUI.png` (`app.py`), con botones Next/Cancel.
- Archivos previstos: `app.py`, `workout_logic.py`, `tests/test_workout_logic.py`, `requirements.txt`, y actualización de `README.md` con instalación y ejecución.
- Criterios de éxito de la Tarea 1: con la tabla real, cada combinación (ejercicio, repeticiones) sale una sola vez; el sorteo nunca devuelve una combinación ya usada; la sesión termina al agotarse todas las combinaciones o al llegar al límite de turnos.
- Criterios de éxito de la Tarea 2: la app se ejecuta con `streamlit run app.py`; muestra ejercicio y repeticiones; Next avanza un turno; Cancel termina la sesión.

**Cambios realizados:** ninguno en código. Solo se creó este registro.

**Plan de pruebas (manual, tras implementar):**
1. Con la tabla cargada, ejecutar el sorteo hasta que aparezca un ejercicio con repeticiones 4 (ej. "Hinge").
2. Verificar que en el siguiente sorteo de ese mismo ejercicio nunca aparezca 4 de nuevo.
3. Resultado esperado: solo aparecen valores distintos de 4 para ese ejercicio.
4. Pulsar Cancel en mitad de la sesión.
5. Resultado esperado: la sesión termina y no se muestran más ejercicios.

**Resultados de pruebas:** ninguna prueba ejecutada (no hay código ni tabla).

**Decisiones tomadas por el usuario:**
1. Plan de dos tareas.
2. Leer la tabla desde el archivo con `openpyxl`; guardar en memoria las repeticiones usadas por ejercicio.
3. Ejercicio elegido al azar. Un ejercicio puede repetirse, pero nunca con la misma repetición.
4. Memoria de sesión, sin SQLite.
5. Botón de reinicio al terminar o cancelar.
6. `git init` local.

**Pendientes:** ninguno de la Tarea 0.

**Pendientes de la Tarea 0 resueltos:** botón "Next"; duración de 70 turnos coincide con 7 × 10 combinaciones.

--------------------------------------------------

## Tarea 1: Lógica del sorteo y pruebas (sin interfaz)

**Tarea y estado:** Completada (aprobada por el usuario; pruebas en verde).

**Plan de trabajo:**
- Objetivo: sortear ejercicios y repeticiones sin repetir una misma pareja (ejercicio + repetición) durante la sesión.
- Funciones:
  - `load_workout_table`: lee `PrisonWorkouts.xlsx` y devuelve ejercicio -> repeticiones.
  - `WorkoutSession.next_turn`: elige un ejercicio al azar entre los que aún tienen repeticiones libres, luego una repetición libre de ese ejercicio.
  - `WorkoutSession.reset`, `history`, `remaining_count`, `is_finished`.
- Archivos: `workout_logic.py`, `tests/__init__.py`, `tests/test_workout_logic.py`, `requirements.txt`.
- Criterios de éxito:
  - Con la tabla real, una sesión completa da 70 turnos distintos que cubren las 70 combinaciones.
  - Ninguna pareja vuelve a salir en la misma sesión.
  - Al agotarse, `next_turn` devuelve `None`.
  - Reiniciar devuelve todas las combinaciones disponibles.

**Cambios realizados:**
- Creado `workout_logic.py` con la lógica y comentarios en español.
- Creado `tests/test_workout_logic.py` con 11 pruebas `unittest`. Se usa la librería estándar para no añadir otra dependencia de pruebas.
- Creado `requirements.txt` con `openpyxl==3.1.5`.
- Creado el entorno local `.venv/` (excluido de Git).
- `git init` local en la carpeta del proyecto. No hay commits.
- Corrección durante las pruebas: al principio se descartaba la fila 1, creyendo que era encabezado. En el archivo esa fila es el ejercicio "Vertical push". Una prueba detectó que la sesión daba 60 turnos en vez de 70. Se corrigió la lectura para incluir todas las filas.
- Decisión de diseño: no hay límite de turnos aparte del agotamiento. Con la tabla real, 70 turnos = 7 × 10 combinaciones, así que ambos criterios coinciden.

**Plan de pruebas (manual):**
1. Abrir una terminal en la carpeta `PrisonWorkoutApp`.
2. Ejecutar `.venv/bin/python -m pip install -r requirements.txt`.
   Resultado esperado: se instala `openpyxl` sin errores.
3. Ejecutar `.venv/bin/python -m unittest discover -s tests -t . -v`.
   Resultado esperado: `Ran 11 tests` y al final `OK`.
4. Ejecutar `.venv/bin/python -c "from workout_logic import load_workout_table, TABLE_PATH; t = load_workout_table(); print(len(t), sum(len(v) for v in t.values()))"`.
   Resultado esperado: `7 70`.

**Resultados de pruebas:**
- Ejecutadas: `python -m unittest discover -s tests -t . -v` con Python 3.14.5 y `openpyxl` 3.1.5.
  - Primera ejecución: 2 fallos, causados por el error de lectura de la fila 1 descrito arriba.
  - Tras la corrección: 11 de 11 pruebas `OK`.
- Paso 4 del plan manual ejecutado: la salida fue `7 70`, como se esperaba.
- Paso 2 verificado con `pip install -r requirements.txt` sin errores; después, las 11 pruebas siguen en `OK`.

**Pendientes:**
1. Tarea 2 (interfaz Streamlit): pendiente de tu aprobación. Aún no está iniciada.

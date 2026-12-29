## Plantilla

Plantilla para aprender a desarrollar aplicaciones con ChatGPT, Codex y Claude Code. Organiza el trabajo en tareas pequeñas con criterios de éxito y pruebas que puedes revisar antes de avanzar.

## Cómo empezar

1. Describe la aplicación que quieres crear en [PROJECT.md](PROJECT.md).
2. Abre la carpeta del proyecto en Codex o adjunta los documentos en ChatGPT. Inicia la sesión con el **Prompt Maestro** de [INSTRUCTIONS.md](INSTRUCTIONS.md), donde también se explica el flujo de trabajo.
3. Consulta [PROGRESS.md](PROGRESS.md) para revisar el plan, los cambios y los resultados de las pruebas.

## Prison Workout: cómo instalar y ejecutar

Requisitos: Python 3 (probado con Python 3.14.5) y la tabla `PrisonWorkouts.xlsx` en la misma carpeta que `app.py`. Las dependencias se fijan en `requirements.txt` (`openpyxl` 3.1.5 y `streamlit` 1.69.0).

1. Crear el entorno virtual (solo la primera vez): `python3 -m venv .venv`
2. Instalar las dependencias: `.venv/bin/python -m pip install -r requirements.txt`
3. Ejecutar la app: `.venv/bin/streamlit run app.py`
4. Probar la lógica y la interfaz: `.venv/bin/python -m unittest discover -s tests -t .`

La app muestra un ejercicio y sus repeticiones. El spinner **Factor** (de 1 a 10) multiplica las repeticiones para dar el **total a ejecutar**; por ejemplo, 4 repeticiones con factor 2 dan 8. Pulsa **Next** para el siguiente turno y **Cancel** para terminar. Al terminar o cancelar aparece **Reiniciar**.

Reglas del sorteo:
- Hay 70 turnos: 7 ejercicios × repeticiones de 1 a 10. Cada pareja (ejercicio + repeticiones) sale una sola vez en la sesión.
- El ejercicio se elige al azar, pero nunca es el mismo que el turno anterior. Así cada ejercicio tiene un descanso entre turnos.
- La sesión termina en el turno 70, o antes si cancelas.

Formato de la tabla `PrisonWorkouts.xlsx` (primera hoja):
- Columna A: nombre del ejercicio. No puede repetirse, ni siquiera cambiando mayúsculas o minúsculas.
- Columnas B a K: repeticiones, números enteros de 1 a 10. Las celdas vacías se ignoran.
- No escribas nada en las columnas L en adelante: si hay datos ahí, la app muestra un error.
- Si la tabla no permite sortear sin repetir un ejercicio seguido (por ejemplo, un ejercicio con más repeticiones que el resto), la app muestra un error y no inicia la sesión.
- Si la tabla tiene un error, la app lo muestra en pantalla. Corrige el archivo y recarga la página: la app vuelve a leerlo sin reiniciar el servidor.

Las reglas están en `workout_logic.py`. Las pruebas automáticas cubren la lógica y la interfaz; para comprobarlas, ejecuta el paso 4.
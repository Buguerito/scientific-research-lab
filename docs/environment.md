# Entorno Python reproducible

El proyecto se ejecuta desde la raíz sin instalar un paquete. pyproject.toml declara Python 3.12 y las dependencias directas. uv.lock bloquea la resolución y los artefactos. requirements.txt es una exportación para pip. La versión 0.0.0 identifica el proyecto local sin publicar una versión de distribución.

## Reproducir

En una copia limpia usa los comandos del README. Para conservar un entorno enriquecido con PyTorch u otras herramientas, selecciona primero un destino distinto en una terminal nueva. Una sincronización exacta puede retirar paquetes ajenos al bloqueo. En PowerShell:

~~~powershell
$env:UV_PROJECT_ENVIRONMENT = '.lab/general'
uv lock --check
uv sync --locked --python 3.12.13
uv run --locked python -m lab doctor
uv run --locked python -m lab example physics
uv run --locked --group test python -m unittest discover -v
uv run --locked python -m lab evaluate
~~~

En POSIX usa `export UV_PROJECT_ENVIRONMENT=.lab/general`. Cierra la terminal para descartar la selección. El entorno de validación local ya sincronizado está en .lab/phase01/venv. No se versiona.

## Validación de fase 1

Se ejecutó el benchmark H en Windows x64 con uv 0.11.20 y CPython 3.12.13. La sincronización limpia con `uv sync --locked --group test` instaló únicamente los cuatro paquetes fijados. Las pruebas y la evaluación posteriores se ejecutaron con uv sin acceso al índice. La huella SHA-256 del uv.lock local fue `CA7E17D9D983E852A1655B9925CDA2B5B113EDF41DC782DD9B7BB763FBAC1298`.

| Comprobación | Resultado |
|---|---|
| uv lock --check y uv pip check sobre el entorno aislado | Bloqueo vigente y dependencias compatibles |
| uv run --locked --group test python -m unittest discover -v | 30 superadas, 0 fallos, 0 omitidas |
| uv run --locked python -m lab evaluate | Matemáticas 4/4, detección de errores 5/5, bibliografía simulada 8/8, reproducibilidad y controles verificados 4/4 |
| Comparación de runs[].sha256 entre entornos | Coincidencia en math, physics, finance y ai |
| Perfiles | doctor arrancó sin paquetes científicos. Se probaron las importaciones de precision, symbolic y numerical sucesivamente en un entorno auxiliar. uv recurrió a copias al no poder crear enlaces físicos |
| Lean preexistente | Comprobación de tipos superada. La revisión semántica sigue pendiente |

Evidencia local en `.lab/phase01/` con before.json, after.json y tests.log. No se midieron tokens, otros sistemas operativos, GPU ni servicios bibliográficos en vivo. No se iniciaron fases posteriores.

## Perfiles

Usa un destino diferente por perfil. Para mantener una selección mínima utiliza las mismas opciones de grupo en sync y run.

| Necesidad | Opciones de uv |
|---|---|
| Núcleo y biblioteca, SQLite con FTS5 | `--no-default-groups` |
| Precisión arbitraria | `--only-group precision` |
| NumPy, SciPy y mpmath | `--only-group numerical` |
| SymPy y mpmath | `--only-group symbolic` |
| Ejemplos y evaluación | science de forma predeterminada |
| unittest, pytest y propiedades Hypothesis desde la fase 2 | `--group test` o `--group dev` |

Los perfiles parciales sirven para scripts independientes. lab.examples importa los cuatro paquetes al cargar. El ejemplo torch y el piloto compacto necesitan además un entorno ML específico. Conserva el entorno ML y su configuración de CPU o GPU por separado. Lean, CUDA y COPS quedan fuera de uv. No se han añadido dependencias para fases futuras.

## Cambios controlados

Para añadir una dependencia usa `uv add --no-sync --group GRUPO "paquete==VERSION"`. Para cambiar un pin modifica su versión con el mismo comando. Para una dependencia transitiva permitida por las restricciones usa `uv lock --upgrade-package paquete`. Revisa el diff del bloqueo, sincroniza en un entorno aislado y repite las pruebas. Para regenerar la compatibilidad con pip:

~~~powershell
uv export --locked --no-hashes --no-emit-project --output-file requirements.txt
~~~

Con pip crea un entorno vacío de Python 3.12, actívalo y usa `python -m pip install -r requirements.txt`. Esta vía no verifica los hashes del lock. Para volver al entorno anterior, deja de seleccionar el entorno aislado y usa el intérprete original. Para revertir la migración completa, recupera README y requirements.txt de 8819c69 en una copia aparte y omite pyproject.toml y uv.lock. No borres .lab ni research.

En cada experimento conserva el comando, parámetros, semilla, commit, huella de uv.lock, salida de `uv --version`, `uv run --locked python -VV`, sistema, arquitectura y configuración BLAS o dispositivo aplicable. El lock no fija CPU, BLAS, GPU ni redondeo. Para investigación con condiciones adicionales guarda también sus versiones en el expediente.

Documentación consultada: [grupos](https://docs.astral.sh/uv/concepts/projects/dependencies/), [bloqueo, sincronización y exportación](https://docs.astral.sh/uv/concepts/projects/sync/) y [entornos aislados](https://docs.astral.sh/uv/concepts/projects/config/).

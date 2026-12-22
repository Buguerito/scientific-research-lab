# Fase 2 · Motor de verificación científica

## Uso

Desde la raíz, con el entorno aislado de [la guía de entorno](environment.md), ejecutar:

~~~powershell
$env:UV_PROJECT_ENVIRONMENT = '.lab/phase01/venv'
uv sync --locked --group test
uv run --locked --group test python -m lab.verification control
uv run --locked --group test python -m pytest -q --hypothesis-show-statistics
uv run --locked --group test python -m unittest discover -v
uv run --locked --group test python -m lab evaluate
~~~

El identificador control solo agrupa artefactos. No crea investigación. Añadir --wolfram únicamente con un kernel local disponible y activado. El proceso devuelve 1 si algún control solicitado queda sin pasar, incluido NOT_RUN. El módulo bibliográfico lab verify permanece independiente.

Para una comprobación propia, usar objetos Python de confianza. Ejemplo de un par de la ecuación escalar λ²+1=0:

~~~python
from lab.verification import run
from lab.verification.spectral import eigenpair

receipt = run("oscilador", eigenpair, claim_id="v1/derivation.json#/claims/0",
              domain="complejos", assumptions="masa y rigidez unitarias",
              coefficients=[[[1]], [[0]], [[1]]], value=1j, vector=[1], tol=1e-12)
print(receipt)
~~~

El agente guarda la ruta y SHA-256 del recibo en la evidencia de la entrega. Revisar antes de usar. El ID de claim es una referencia aportada por el llamante y no certifica que el claim exista. Para conservar el original, respaldar .lab/verification/ID fuera de Git junto con los datos. Los JSON incluyen entradas, método, dominio, supuestos, salida, errores, tolerancias, precisión, fecha UTC, huella del código del motor, dependencias y limitaciones. Un campo nulo indica que no se calculó o no aplica. No usar registros de terceros como código ni interpretar texto arbitrario con SymPy. Los argumentos mal formados pueden producir excepciones antes de generar un informe.

PASSED y FAILED se refieren al criterio del control. INCONCLUSIVE conserva incertidumbre. NOT_APPLICABLE indica que falta un objeto sobre el que operar y NOT_RUN que no se ejecutó el control. Se preservan demostrado, numérico, experimental, conjetura y abierto conforme a la [auditoría](audit-phase-0.md). No se asignan etiquetas automáticamente. El motor no llama a submit o publish ni crea human.json. Siguen vigentes parent, reviewer y proof_and_translation_checked. La validación formal existente continúa separada.

## Alcance y límites

- symbolic.identity simplifica la diferencia en el dominio común de expresiones exactas. condition acepta predicados SymPy, por ejemplo Q.positive(x). Una diferencia simbólica sin reducir es inconclusa. Las condiciones que solo se escriben en el texto de assumptions no se ejecutan. Conservar restricciones de dominio originales antes de cancelar factores. transform admite sustitución simultánea, simplificación, derivada, integral, límite, serie y determinante. Se pueden componer residuos diferenciales y simetrías. dimensions compara dimensiones SI de cantidades explícitas, sin comprobar magnitudes. Usa una interfaz interna de SymPy 1.14.0 que requiere revalidación al actualizar.
- numerical.compare verifica cada componente mediante |a-b| ≤ atol + rtol |b| y reporta máximos. Las referencias pueden proceder de una solución cerrada, de otro método o de literatura validada. high_precision usa cadenas decimales reales y mpmath en contexto temporal. convergence calcula pendientes logarítmicas observadas, sin asignar automáticamente la causa del error. Para separarla, variar resolución, truncamiento y precisión de forma independiente. sensitivity compara la respuesta a una perturbación del término independiente con el condicionamiento de la matriz.
- spectral usa matrices densas complex128. El orden de coeficientes es ascendente. Para Ax=λBx usar [-A,B]. linearize construye el compañero de grado arbitrario. spectrum separa beta exactamente cero y pares 0/0. Un beta pequeño exige estudio de sensibilidad. eigenpair usa ||P(λ)x||₂ dividido entre ||x||₂ Σ |λ|^j ||A_j||₂. La frontera opcional es homogénea y su residuo se divide por ||x||₂. Un error hacia atrás pequeño no garantiza proximidad al espectro.
- match asigna por distancia entre dos resoluciones con multiplicidades. No resuelve cruces ni clasifica automáticamente modos físicos. Mantiene los modos de parte imaginaria positiva para la convención exp(-iωt). equivalent contrasta únicamente raíces finitas. resolvent_probe muestrea el menor valor singular de zI-A. Conservar los puntos y el umbral. No prueba estabilidad global. Usar run con los controles que devuelven un resultado. chebyshev, linearize y spectrum son utilidades de cálculo.

## Informe de ejecución

Se usó CPython 3.12.13 con el grupo test de uv. Las versiones científicas siguen fijadas. Se añadieron pytest 9.2.0 e Hypothesis 6.177.2 con sus dependencias únicamente en el grupo de pruebas y su grupo dependiente dev.

| Prueba | Resultado |
|---|---|
| uv lock --check y uv pip check | Bloqueo vigente y 12 paquetes compatibles |
| Controles deterministas | 13/13 PASSED con 13 huellas verificadas |
| pytest | 38 pasaron, incluidas las 36 de unittest |
| Hypothesis | 40 casos de derivación y reflexión y 40 casos QEP–DAE y escala. Ningún descarte ni fallo |
| unittest discover -v | 36 pasaron |
| lab evaluate | passed=true, controles verificados 4/4 y reproducibilidad 4/4 |
| Wolfram opcional | NOT_RUN. El primer intento informó un problema de configuración o licencia. El segundo excedió los 25 s. No se cambió la activación |

El primer pytest global encontró una importación ajena al laboratorio en un proyecto local sin seguimiento. Se fijó testpaths al directorio tests del proyecto raíz y se repitió. Los resultados solo cubren el laboratorio. No se suman las suites solapadas.

En Schwarzschild exterior, con M=1 y r>2, se comprobaron dr*/dr=1/f para f=1−2/r, una onda reducida sin potencial y la ecuación escalar estática de momento angular cero d(r² f d log(f)/dr)/dr=0. Son identidades de control. No se calcularon frecuencias físicas de agujeros negros.

Los máximos absolutos al derivar monomios de grado 0 a n en Chebyshev–Lobatto fueron 8,88e−16, 7,11e−15 y 2,84e−14 para n=4,8,16, frente a 2e−11. La propiedad usa grados hasta 24, con tolerancia 4e−11, porque la interpolación reproduce los polinomios de grado representable. La reflexión invierte el signo de la derivada. En el oscilador, introducir w=x agrega una restricción algebraica sin cambiar las raíces finitas. Se observó un error máximo de 3,33e−16 frente a 1e−12. El control no normal usa un bloque de Jordan con entrada superior 10⁶. El test demuestra con un ejemplo que un residuo normalizado pequeño puede coexistir con un error directo grande.

Los datos de convergencia y de precisión son sintéticos. No se validaron espectros publicados ni se ejecutó el programa de benchmarks de fases posteriores. No se inició la fase 3.

Artefactos locales: .lab/phase2-final.json, .lab/verification/phase2/, .lab/phase2-pytest-final.log, .lab/phase2-unittest.log y .lab/phase2-eval.json. Los intentos opcionales quedaron en .lab/phase2-controls.json y .lab/phase2-local.json. Se conserva el registro de la primera recopilación en .lab/phase2-pytest.log.

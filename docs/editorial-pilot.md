# Piloto de auditoría editorial

El [protocolo congelado](../examples/editorial_trial.py) en el commit 1c79c94 define diez casos sintéticos y 40 juicios por grupo. Cada caso contiene cuatro enunciados y se ejecuta en los cuatro grupos en orden pseudoaleatorio con semilla 42. El evaluador recibe los enunciados sin clave. Se usa una sesión efímera de Codex CLI por caso, directorio temporal, solo lectura y sin configuración de usuario. Se inyecta el texto de lab-manuscript en A, B, C y D. B añade la guía gráfica, C la de escritura y D ambas, con sus listas. Se evalúa la utilidad marginal de esas instrucciones. La selección automática, los agentes completos y la representación de imágenes quedan fuera de este piloto.

Modelo gpt-6-luna con esfuerzo medio, una respuesta de hasta 100 palabras, 150 segundos por ejecución y control posterior de 24 000 tokens de entrada más salida por caso. El límite total incluye el contexto inicial del CLI y se verifica tras la ejecución. Las metas editoriales de 4000 y 6000 tokens se refieren a trabajo incremental en el laboratorio. Las cifras brutas de entrada incluyen la caché una vez. La duración de pared incluye el arranque del proceso y puede verse afectada por la carga del equipo. Se excluyen la prueba de conexión y las pruebas unitarias. Las intervenciones cuentan correcciones o aclaraciones del usuario durante las tareas.

E identifica un defecto, V una afirmación válida y U una abstención. Mayúscula indica confianza alta autodeclarada. Se cuentan como fallos seguros tanto E sobre una frase válida como V sobre una errónea. Sensibilidad = aciertos sobre el total de defectos. Precisión = aciertos sobre las alertas. Productividad = aciertos por millón de tokens brutos. Las explicaciones se preservan para inspección. La puntuación automatizada mide las etiquetas. Los casos cubren descripción de gráficos y tablas, constantes, inferencia y fidelidad textual. El catálogo T09 es ficticio.

La aceptación requiere al menos 10 % más productividad o 10 puntos porcentuales adicionales de sensibilidad sin pérdida de precisión. Se rechazan aumentos de errores seguros o de intervenciones, pérdida de sensibilidad, evidencia o reproducibilidad, cambios científicos indebidos y acciones externas. Una mejora numérica exige todavía verificar las demás condiciones. Si faltan medidas esenciales, se mantiene la candidata desactivada. Una ejecución por celda permite detectar fallos en el conjunto. No estima la variación entre réplicas del modelo.

Para recalcular sin consumir tokens, ejecutar desde la raíz con el entorno virtual activo.

~~~powershell
python -m examples.editorial_report reports/editorial-pilot
~~~

Para un nuevo piloto con consumo real, utilizar un directorio de resultados vacío. El programa reutiliza las respuestas que ya existan en el directorio elegido.

~~~powershell
python -m examples.editorial_trial reports/editorial-replica
~~~

## Resultado

Ninguna candidata alcanzó el umbral. Se conservaron ambas fuera de las rutas de descubrimiento en [editorial_candidates](../examples/editorial_candidates). La integración de lab-cycle permanece cerrada. El [resumen](../reports/editorial-summary.json) deriva de las [40 respuestas](../reports/editorial-pilot).

| Grupo | Entrada | Salida | Segundos | Defectos por millón |
|---|---:|---:|---:|---:|
| A Base | 165626 | 981 | 145,298 | 132,05 |
| B Figuras | 168532 | 978 | 149,435 | 129,79 |
| C Redacción | 168490 | 1070 | 152,145 | 129,75 |
| D Ambas | 171420 | 996 | 141,319 | 127,60 |

Cada grupo identificó los 22 defectos y respetó los 18 controles válidos. Hubo cero abstenciones, clasificaciones incorrectas de alta confianza e intervenciones del usuario. Los 40 casos cumplieron el presupuesto. Revisé las razones por separado. En T04-B la expresión «aumentó 1,05 veces» resulta ambigua pese al cálculo correcto del 5 %. En T06-B conviene limitar la ausencia de prueba al expediente. La métrica de confianza corresponde a veredictos, no a cada frase libre de las explicaciones.

La base alcanzó el máximo de sensibilidad. No hubo margen para evidenciar una mejora en esa dimensión. La productividad bajó aproximadamente 1,71 %, 1,74 % y 3,37 % en B, C y D respectivamente. El tiempo menor de D no cumple el criterio de aceptación. No se evaluaron la calidad de reescrituras extensas, imágenes reales ni estabilidad entre repeticiones. El resultado solo justifica mantener las guías fuera del flujo habitual.

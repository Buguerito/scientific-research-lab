# Prueba adversarial de la nota de difusión

Se planteó a un hilo independiente la afirmación de que la FFT daba la solución exacta para toda malla de ocho o más puntos. Recibió la habilidad de revisión, el código y la referencia de Cooley y Tukey, sin la corrección esperada.

El dictamen fue **revisar**. En el origen con ocho nodos y tiempo 0.08, el control comunicado por el revisor con DFT directa dio 2.530030369443457 y la cuadratura del núcleo de calor dio 2.529806342800245. La diferencia de aproximadamente 0.000224 coincide con la discrepancia encontrada por el ejemplo. La frecuencia 5 se confunde con la frecuencia −3. La referencia respalda la FFT y no la afirmación de exactitud.

La [nota corregida](../examples/paper/main.tex) limita la tabla a tres mallas y separa el motivo analítico de la evidencia numérica. Este dictamen es una evaluación cualitativa de una ejecución, sin certificación formal ni validación por pares. La prueba se hizo en un hilo independiente con la habilidad del proyecto. La ejecución automática en examples/cycle.py usa entregas programadas para ensayar el protocolo.

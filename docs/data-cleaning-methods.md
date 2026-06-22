# Limpieza y preparación de datos

Texto orientado a la sección *Métodos* de la tesis. Describe el procedimiento
de depuración de respuestas del cuestionario en línea, expresado en términos
estadísticos y de diseño de investigación, sin referencia a la implementación
computacional.

**Fuente de verdad operativa:** criterios versionados en
[`config/exclusion_criteria.yaml`](../config/exclusion_criteria.yaml) y resumen
auditable en [`outputs/reports/cleaning_summary.md`](../outputs/reports/cleaning_summary.md).

---

## 1. Objetivo y diseño general

Tras la recolección de datos mediante encuesta autoadministrada (Qualtrics), se
aplicó un **protocolo de limpieza secuencial en cuatro etapas** para obtener la
muestra analítica. El objetivo fue:

1. Restringir el análisis a participantes **elegibles** y con **información
   suficiente** para las variables centrales (demografía, conocimientos y
   consumo).
2. Detectar y tratar **respuestas de baja calidad** (abandono temprano,
   completitud apresurada).
3. Imponer **límites plausibles** sobre frecuencias de consumo declaradas.
4. Identificar **valores extremos** en la ingesta diaria estimada de cafeína.

El procedimiento distingue cuatro tipos de acción sobre cada observación
(respondente):

| Acción | Efecto en el análisis |
|---|---|
| **Exclusión** | La observación se retira de la muestra analítica. |
| **Recorte (*capping*)** | El valor se limita a un umbral superior y se conserva la observación. |
| **Marcado (*flag*)** | La observación se mantiene, pero se anota para revisión o análisis de sensibilidad. |
| **Recodificación** | Corrección unívoca de un valor inconsistente (reservada para casos sin ambigüedad). |

Ninguna exclusión es silenciosa: cada observación retirada queda registrada con
el criterio que la motivó y se conserva en un archivo de cuarentena para
auditoría.

---

## 2. Criterio de completitud basado en contenido

En lugar de exigir que la plataforma marque la encuesta como “finalizada”
(`Finished = True`), se adoptó un criterio de **completitud basado en
contenido**, más adecuado para encuestas largas en las que un participante puede
aportar respuestas válidas en los bloques centrales sin alcanzar el cierre
formal del instrumento.

Una observación se considera **incompleta para el análisis** si cumple
*cualquiera* de las condiciones siguientes:

- **Abandono temprano:** progreso de completitud inferior al 50 %  
  \[
  \text{Progress} < 50
  \]

- **Campos nucleares ausentes:** edad (`edad`) o puntaje de conocimientos
  (`conocimiento_score`, escala 0–16) en blanco.

- **Ausencia de información de consumo:** ninguna de las preguntas puerta
  (bebidas energéticas, café, té, gaseosa) fue respondida.

Las observaciones con progreso entre 50 % y 100 % que contienen los bloques
requeridos **se conservan**, aunque la plataforma no las haya marcado como
finalizadas. En la exportación analizada (21 de junio de 2026), tres
observaciones de este tipo fueron recuperadas.

---

## 3. Criterios de elegibilidad muestral

Se aplicaron filtros de **elegibilidad** alineados con el diseño del estudio
(población objetivo: estudiantes universitarios chilenos de la Región
Metropolitana):

| Criterio | Condición de exclusión |
|---|---|
| Nacionalidad / residencia | Respuesta negativa a ser chileno |
| Condición de estudiante | Respuesta negativa o en blanco a cursar pregrado |

Los indicadores automáticos de duplicidad y de uso compartido de dispositivo
generados por la plataforma **no se utilizaron como criterio de exclusión**,
dado el riesgo de falsos positivos en contextos de acceso compartido; se
conservan como variables descriptivas para reporte.

---

## 4. Etapa 1 — Exclusión dura (elegibilidad y completitud)

Esta etapa aplica los criterios de las secciones 2 y 3 mediante reglas
lógicas booleanas sobre cada fila de datos. La primera regla incumplida
determina la causa de exclusión registrada.

**Resultado observado:** de \(N_0 = 434\) respuestas brutas, \(N_1 = 374\)
permanecieron tras esta etapa (\(n = 60\) excluidas).

| Regla | \(n\) excluidas |
|---|---:|
| Campo nuclear ausente | 39 |
| Progreso inferior al 50 % | 21 |

---

## 5. Etapa 2 — Calidad de la respuesta

### 5.1 Detección de completitud apresurada (*speeders*)

Se utilizó el **tiempo total de respuesta** registrado por la plataforma
(`duration_seconds`) como indicador de atención mínima. Una observación se
excluye si:

\[
T < T_{\min}, \quad T_{\min} = 180 \text{ s}
\]

El umbral de 180 segundos (3 minutos) se seleccionó como balance entre
descartar respuestas claramente apresuradas y no eliminar participantes
válidos. Se realizó un **análisis de sensibilidad** variando
\(T_{\min} \in \{120,\ 180,\ 300\}\) segundos; el tamaño muestral final
permaneció estable en \(N = 372\) para 120 y 180 s, y descendió a 368 solo
con el corte más estricto de 300 s, lo que respalda la elección de 180 s.

### 5.2 Puntaje de conocimientos obligatorio

Dado que el puntaje de conocimientos es variable central para la hipótesis
principal, se excluyeron observaciones con puntaje ausente:

\[
\text{conocimiento\_score} = \varnothing
\]

En la corrida actual, las observaciones que habrían fallado esta regla ya
habían sido excluidas en la Etapa 1 por campos nucleares ausentes; por ello,
esta etapa no redujo adicionalmente el tamaño muestral.

**Resultado:** \(N_2 = N_1 = 374\).

---

## 6. Etapa 3 — Límites plausibles sobre frecuencias de consumo

### 6.1 Coerción numérica

Las frecuencias diarias declaradas por ítem de bebida se convirtieron a
variables numéricas. Las celdas vacías se interpretaron como **cero consumos**
(“no consumí este producto hoy”). Valores no numéricos se trataron como
ausentes y, posteriormente, como cero.

### 6.2 Restricciones sobre conteos

Sea \(c_i\) la frecuencia declarada del ítem \(i\) (unidades por día), con
\(i = 1, \ldots, p\) productos del cuestionario.

**Conteos negativos (error lógico).** Se excluye la observación si:

\[
\exists\, i : c_i < 0
\]

**Límite por ítem (recorte).** Para un umbral \(L_{\text{item}} = 100\):

\[
c_i' = \min(c_i,\ L_{\text{item}})
\]

Los valores recortados se marcan para trazabilidad; la observación se conserva.
Esta política prefiere **atenuar el efecto de un único valor extremo** antes
que eliminar al participante completo.

**Límite sobre el total diario (exclusión).** Sea el total de bebidas:

\[
D = \sum_{i=1}^{p} \max(c_i,\ 0)
\]

Se excluye si \(D > L_{\text{total}} = 100\), umbral considerado
fisiológicamente y metodológicamente implausible para consumo declarado en un
solo día.

**Resultado observado:** \(N_3 = 373\) (1 exclusión por total diario superior
al umbral).

---

## 7. Etapa 4 — Valores atípicos en ingesta de cafeína

### 7.1 Estimación de la ingesta diaria de cafeína

Antes de evaluar atípicos, se construyó la variable derivada **cafeína total
diaria** (mg/día) como combinación lineal de frecuencias y contenido de
cafeína por porción:

\[
C = \sum_{i=1}^{p} c_i \cdot m_i
\]

donde \(m_i\) es el contenido de cafeína (mg) asociado a una porción del
producto \(i\), según referencias de mercado chileno (Red Bull, Monster,
Score, Nescafé, Coca-Cola, etc.). Solo se utilizan las frecuencias del bloque
de **consumo real**; el bloque hipotético (“¿tomaría más?”) se excluye del
cálculo.

Los coeficientes \(m_i\) constituyen estimaciones iniciales sujetas a
verificación contra etiquetas de producto; cualquier revisión posterior debe
replicarse sobre el conjunto limpio para mantener coherencia metodológica.

### 7.2 Umbral fisiológico absoluto

Se excluyeron observaciones con ingesta estimada superior a un límite de
seguridad extrema:

\[
C > 2000 \text{ mg/día}
\]

Este valor excede ampliamente las dosis tóxicas agudas reportadas en
literatura clínica y funciona como filtro de **implausibilidad absoluta**, no
como criterio clínico de riesgo habitual.

### 7.3 Volumen de bebidas energéticas

Sea \(D_{\text{BE}}\) la suma de frecuencias diarias de bebidas energéticas.
Se excluye si:

\[
D_{\text{BE}} > 15
\]

En la corrida actual, ninguna observación adicional fue excluida por esta regla.

### 7.4 Detección de atípicos por rango intercuartílico (IQR)

Para identificar valores extremos **relativos** a la distribución muestral de
\(C\), se aplicó el criterio clásico de Tukey ampliado al extremo superior:

\[
\text{IQR} = Q_3 - Q_1, \qquad
U = Q_3 + k \cdot \text{IQR}, \quad k = 3
\]

Una observación se **marca** (no se excluye automáticamente) si \(C > U\). El
multiplicador \(k = 3\) corresponde a una regla conservadora que señala
colas extremas sin descartar de forma agresiva la variabilidad legítima del
consumo en población universitaria.

**Resultado observado:** \(N_4 = N_{\text{final}} = 372\); 1 exclusión por
\(C > 2000\); 6 observaciones marcadas como atípicas por IQR.

---

## 8. Resumen del embudo muestral

Embudo de retención para la exportación del 21 de junio de 2026:

| Etapa | Criterio principal | \(N\) restante | Excluidas en etapa |
|---|---|---:|---:|
| Bruta | — | 434 | — |
| 1 | Elegibilidad y completitud | 374 | 60 |
| 2 | Calidad (tiempo, puntaje) | 374 | 0 |
| 3 | Límites de frecuencia | 373 | 1 |
| 4 | Atípicos de cafeína | **372** | 1 |

**Tamaño muestral analítico final:** \(N = 372\) (85,7 % de la muestra
bruta).

---

## 9. Análisis de sensibilidad

Para evaluar la robustez del tamaño muestral frente al umbral de tiempo mínimo,
se replicó el protocolo completo con \(T_{\min} \in \{120,\ 180,\ 300\}\)
segundos:

| \(T_{\min}\) (s) | \(N_{\text{final}}\) |
|---:|---:|
| 120 | 372 |
| 180 | 372 |
| 300 | 368 |

La estabilidad de \(N\) entre 120 y 180 s indica que las exclusiones por
tiempo apresurado ya habían sido capturadas en su mayoría por los criterios de
completitud de la Etapa 1; el corte de 300 s elimina cuatro observaciones
adicionales y se reporta como escenario más conservador.

---

## 10. Trazabilidad y reproducibilidad

Para garantizar transparencia metodológica:

- Los umbrales aplicados se archivan en una **instantánea congelada** de
  criterios al momento de la corrida.
- Cada exclusión queda registrada con identificador de respuesta, etapa, regla
  y acción aplicada.
- Las observaciones excluidas se agrupan por etapa en archivos de cuarentena
  para revisión manual.

Este diseño permite que un lector independiente reconstruya la muestra
analítica, audite decisiones caso a caso y evalúe el impacto de umbrales
alternativos — requisito central en investigación cuantitativa con datos de
encuesta.

---

## 11. Variables derivadas posteriores a la limpieza

Sobre el conjunto depurado se calculan, entre otras, las siguientes variables
para el análisis inferencial y descriptivo:

- **Nivel de conocimiento categórico:** partición del puntaje continuo en
  terciles muestrales (\(Q_1\), mediana por tercio) o, en su defecto, división
  por la mediana muestral si la variabilidad no permite tres estratos.
- **Superación del límite diario recomendado:** indicador binario
  \( \mathbb{1}(C > 400\ \text{mg}) \), según referencias de salud pública.
- **Condición de consumidor de bebidas energéticas:** indicador binario
  \( \mathbb{1}(D_{\text{BE}} > 0) \).

Estas transformaciones se aplican **después** de la limpieza, de modo que los
criterios de exclusión no dependen de variables construidas ex post.

---

## Referencias metodológicas sugeridas para la tesis

- Tukey, J. W. (1977). *Exploratory Data Analysis.* — regla IQR para atípicos.
- Meade, A. W., & Craig, S. B. (2012). Identifying careless responses in survey
  data. *Psychological Methods.* — criterios de calidad en encuestas en línea.
- Literatura sobre límites de ingesta diaria de cafeína (p. ej. FDA / EFSA) —
  para contextualizar el umbral de 400 mg en variables derivadas.

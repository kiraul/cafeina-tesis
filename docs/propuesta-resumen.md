# Resumen de la propuesta (research summary)

Condensed reference of the thesis proposal, extracted to keep the analysis
aligned with the research design. Source:
*Propuesta para tesis (rev. AP 8 de mayo).docx*.

## Título

**¿Consumo informado? Evaluación de los conocimientos de cafeína y la
prevalencia de su consumo en estudiantes universitarios de la Región
Metropolitana.**

## Pregunta y enfoque

Entender la relación entre los **conocimientos** de estudiantes universitarios
chilenos sobre la cafeína y las bebidas energéticas (BE), y sus **hábitos de
consumo**. Estudio transversal, no experimental, cuantitativo,
comprobatorio/correlacional.

## Hipótesis central

> Existe una **correlación inversa** entre el nivel de conocimiento sobre los
> riesgos y componentes de las BE y el volumen de consumo diario: a menor
> conocimiento (etiquetado, riesgos, efectos secundarios, dosificación), mayor
> la frecuencia y cantidad de ingesta.

## Objetivos específicos

1. **Identificar** la frecuencia, cantidad y momentos de consumo de BE y de
   cafeína en general en la población de estudio. → `03_descriptive_consumption`
2. **Evaluar** el nivel de conocimiento sobre composición de bebidas (cafeína,
   taurina, azúcar, otros ingredientes), efectos negativos (cardiovasculares,
   insomnio, ansiedad) y hábitos saludables. → `04_knowledge_scoring`
3. **Comparar** el consumo entre quienes tienen alto vs. bajo conocimiento.
   → `05_hypothesis_testing`

## Universo / muestra

- Estudiantes de **pregrado** de universidades chilenas en la **Región
  Metropolitana**; recolección en una universidad privada.
- Foco etario: **18-25 años** (referencia descriptiva de la propuesta; no se
  aplican exclusiones por edad en la limpieza).
- Instrumento: encuesta en **Qualtrics** (demográficas, consumo, hábitos,
  efectos adversos, percepciones, y una **prueba de conocimientos**).

## Análisis planificado

- **Correlación**: coeficiente de Pearson (este workspace usa Spearman por
  defecto dada la asimetría esperada del consumo; configurable).
- **Chi-cuadrado** para contrastación de hipótesis.
- Búsqueda de **patrones emergentes** no previstos en la hipótesis inicial.
  → `06_exploratory_patterns`
- Herramientas mencionadas en la propuesta: Excel / R / GraphPad Prism. Este
  workspace implementa el análisis en **Python**.

## Variables clave (operacionalización)

| Concepto | Variable derivada | Fuente |
|---|---|---|
| Conocimiento | `conocimiento_score` (SC0, 0-16) y `conocimiento_nivel` (tertiles) | prueba Qualtrics |
| Consumo de cafeína | `cafeina_mg_dia` | conteos x `caffeine_content.yaml` |
| Consumo de BE | `be_consumidor`, volumen BE/día | conteos `be_*` |
| Riesgo | `supera_limite_400mg` | umbral EFSA/FDA |

## Notas

- Los valores de mg en `config/caffeine_content.yaml` son **estimaciones
  iniciales** (`needs_verification: true`); deben verificarse con etiquetas de
  productos del mercado chileno antes de reportar totales finales.

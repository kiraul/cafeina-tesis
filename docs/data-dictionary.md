# Data dictionary

Maps the raw Qualtrics export to semantic variable names. The authoritative,
machine-readable mapping is [`config/column_map.yaml`](../config/column_map.yaml),
keyed by **ImportId** (the only unique column identifier in the export).

## Header structure

The raw CSV has three header rows before data:

| Row | Content | Unique? |
|---|---|---|
| 0 | Question codes (`Q1`, `Q2`, `Q41_1`, ...) | No - codes collide across blocks |
| 1 | Spanish labels | No |
| 2 | ImportId JSON (`{"ImportId":"QID1"}`) | **Yes** - used for renaming |

**Duplicate-code caveat:** the survey has two blocks that reuse the same codes:

- **Block A (actual consumption):** columns 19-96, 139-154.
- **Block B (hypothetical "¿tomaría más?"):** columns 97-138, codes `Q2`..`Q16`
  collide with Block A. These are renamed with a `hipo_` prefix and are **not**
  used to compute `cafeina_mg_dia`.

## Column domains

| Domain | Examples (semantic) | Notes |
|---|---|---|
| Metadata | `response_id`, `finished`, `progress`, `duration_seconds`, `dup_flag`, `ballot_stuffing_flag` | Qualtrics system fields |
| Demographics / eligibility | `es_chileno` (Q1), `es_pregrado` (Q2), `edad` (Q3), `genero` (Q4), `carrera` (Q5), `ano_estudio` (Q6), `apoyo_financiero` (Q8) | eligibility gates for cleaning |
| Attitudes / self-perception | `act_importante_saber`, `act_estudiantes_informados`, `act_consecuencias_graves`, `percibe_consumo_alto`, `nivel_informado_autopercibido`, `seguridad_respuestas` | Likert |
| Knowledge quiz | `k_nescafe_mg`, `k_redbull_mg`, `k_ingesta_maxima`, `k_no_ingrediente`, ... (18 items) | feed `SC0` |
| Knowledge score | `conocimiento_score` (SC0, 0-16) | primary knowledge measure |
| Consumption gates | `toma_be` (Q40), `toma_cafe` (Q43), `toma_te` (Q45), `toma_gaseosa` (Q47), `gaseosa_tipo` (Q48) | yes/no triggers |
| Consumption counts (Block A) | `be_*` (10), `cafe_*` (4), `te_*` (4), `coca_*` (12), `barras_proteina` | numeric per day |
| Hypothetical (Block B) | `hipo_*` | exploratory only |
| Context / motives | `consume_antes_dormir`, `situaciones_be`, `motivos_be`, `situaciones_otras`, `motivos_otras` | multi-select |
| Health | `condiciones_salud`, `problemas_sueno`, `ansiedad`, `efectos_experimentados`, `nota_diferencia_sin_cafeina` | |

## Beverage count groups

Defined under `groups` in `column_map.yaml` and consumed by the cleaning bounds
and `scoring.compute_caffeine_mg`:

- **energy_drink_counts (10):** Red Bull 250/355/473, Monster trad/mango/otro,
  Score original/gorrilla-zero/mango/mojito.
- **coffee_counts (4):** Nescafé, filtrado, espresso, descafeinado.
- **tea_counts (4):** té negro, verde, mate, hierba.
- **soda_counts (12):** Coca normal/cero/light x lata350/lata220/botella591/vaso200.
- **bar_counts (1):** barras de proteína con cafeína.

## Caffeine content

Per-serving mg values live in
[`config/caffeine_content.yaml`](../config/caffeine_content.yaml). Current values
are **initial estimates** (`needs_verification: true`). Verify against
Chilean-market product labels before final reporting.

## Free-text fields (qualitative)

`transporte_otro`, `pastillas_desc`, `otra_forma_texto`, `efectos_otro`,
`situaciones_*_otro`, `motivos_*_otro`. Coded case-by-case in a later session
(deferred).

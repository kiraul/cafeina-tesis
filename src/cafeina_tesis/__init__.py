"""Cafeína Tesis analysis package.

Reusable modules for the *¿Consumo informado?* thesis workspace:

- :mod:`cafeina_tesis.config`     - load YAML configs and resolve project paths
- :mod:`cafeina_tesis.io`         - load the Qualtrics export and apply column map
- :mod:`cafeina_tesis.cleaning`   - staged exclusion pipeline (Phase 1 core)
- :mod:`cafeina_tesis.validation` - consistency checks, outlier flags, bounds
- :mod:`cafeina_tesis.scoring`    - derived variables (caffeine mg/day, knowledge tiers)
- :mod:`cafeina_tesis.analysis`   - correlation, chi-square, group comparisons
- :mod:`cafeina_tesis.viz`        - standard thesis figures
"""

__version__ = "0.1.0"

__all__ = [
    "config",
    "io",
    "cleaning",
    "validation",
    "scoring",
    "analysis",
    "viz",
]

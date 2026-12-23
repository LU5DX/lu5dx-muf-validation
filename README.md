# LU5DX MUF Validation

A study of how well three sources of foF2 predict what is actually heard on HF: the monthly median,
the median corrected by total electron content (Gulyaeva et al., 2026), and the foF2 measured by an
ionosonde near the point of reflection. The predictions are judged against the NCDXF/IARU beacons as
heard by the Reverse Beacon Network, 2011 to 2026.

**The study, with method, results and limits: <https://lu5dx.github.io/lu5dx-muf-validation/>**

## What is here

| | |
|---|---|
| `mufval/` | the code: data set, predictors, scoring |
| `docs/METHOD.md` | method and results of the main study |
| `docs/PILOT.md` | an earlier pilot on two bands and three years |
| `docs/DATASET.md` | the tables of the data set |
| `docs/ROADMAP.md` | what is pending, and the steps to reproduce every result |
| `docs/ACKNOWLEDGEMENTS.md` | data sources and acknowledgements |
| `docs/results/` | the output of each run, pair by pair |
| `tests/`, `tools/` | tests of the geometry, the MUF formula, the score and the documents; a checker of the links of the site |

No data are included. The archive of spots, the TEC maps, the ionosonde soundings and the indices are
obtained from their sources, listed in section 2 of the method, each under its own terms.

## Running it

[uv](https://docs.astral.sh/uv/) takes care of Python and the packages (`pyproject.toml`, `uv.lock`).

```
uv sync
uv run python -m mufval.cli --help
```

The commands, in the order in which the results were produced, are in the table of steps of
`docs/ROADMAP.md`.

The tests, which need no data:

```
uv run --with pytest python -m pytest tests
```

The site is built with MkDocs:

```
uv run --with-requirements requirements-docs.txt mkdocs serve
```

## Licence

Code: GNU GPL v3 (`LICENSE`). Text: CC BY-SA 4.0. The ionosonde data used by the study are not part of
this repository and remain under the licence and the Rules of the Road of GIRO.

73, Martin LU5DX

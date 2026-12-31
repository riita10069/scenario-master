# Vendored ANTLR parsers (L0 grammar cross-check)

Two independent ANTLR4 renderings of the ASAM OpenSCENARIO DSL grammar, generated with **ANTLR 4.13.2**
(Python3 target). Runtime: `antlr4-python3-runtime==4.13.2` (requirements.txt). Used only by `src/parser/l0.py`.

| dir | upstream | revision | grammar | licence |
|---|---|---|---|---|
| `pyosc2/` | https://github.com/PMSFIT/py-osc2 (`osc2parser/openscenario2.g4`) | `ab9afc74698df4b08617d3a99bf91d69dedf135c` (grammar byte-identical) | DSL 2.1 draft | MPL-2.0 (`pyosc2/LICENSE`) |
| `carla/` | https://github.com/carla-simulator/scenario_runner (`srunner/osc2/osc2_parser/OpenSCENARIO2.g4`) | checked against `0790213876fd3bbde39c3aafc22f7004f8d069bc`; see note | DSL 2.0 era | MIT (`carla/LICENSE`) |

`pyosc2/openscenario2DenterHelper.py` (indent/dedent token helper) is py-osc2 source, not generated.

Note on `carla/OpenSCENARIO2.g4`: the vendored grammar names the additive rule `sum`; upstream at the revision
above names it `sumExpression`. No other difference. The generated Python matches the vendored `.g4`.

MPL-2.0: the files under `pyosc2/` are unmodified upstream source / generated output; their source form is the
upstream repository above.

## Regenerate

```sh
curl -fLO https://www.antlr.org/download/antlr-4.13.2-complete.jar
cd src/parser/antlr/pyosc2 && java -jar ../../../../antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor openscenario2.g4
cd ../carla && java -jar ../../../../antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor OpenSCENARIO2.g4
```

Remove the generated `*.interp` / `*.tokens` files afterwards (not needed at runtime).

## Known limitations (reported by L0 as verdict `limitation`)

- `carla`: no `namespace` statement (DSL 2.1 addition). Error recovery skips that line only; with it
  removed, every library file parses cleanly, including `record(...)`.
- `py-osc2`: none for the library files. Both grammars accept DSL 2.2 `record(<kpi>, unit: .., text: "..")`.

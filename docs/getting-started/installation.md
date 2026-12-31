# Installation

Python 3.11.5 or newer.

```bash
pip install git+https://github.com/GeomaticsCaminosUPM/exposure_database
# or with uv
uv add git+https://github.com/GeomaticsCaminosUPM/exposure_database
```

The footprints come from `pygeofeatures`, installed as a dependency.

```text
pygeofeatures @ git+https://github.com/CityScope/pyGeoFeatures.git@more-sources-and-layers
```

| Extra | For |
|---|---|
| `notebook` | the example notebook with its widgets |

## Development

```bash
uv sync
uv run pytest
```

`[tool.uv.sources]` points to sibling checkouts (`../footprint_attributes`, ...) for local development. pip and Colab installs use the GitHub URLs.

Build the documentation:

```bash
uv run --no-project --with-requirements docs/requirements.txt mkdocs build --strict
```

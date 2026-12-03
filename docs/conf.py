"""Sphinx configuration for exposure_database."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath("../src"))

project = "exposure_database"
copyright = "2026, Ureña-Pliego M."
author = "Ureña-Pliego M."
release = "0.1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx.ext.intersphinx",
    "myst_parser",
    "nbsphinx",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_include_init_with_doc = False
napoleon_use_rtype = False

autodoc_default_options = {
    "members": True,
    "undoc-members": False,
    "show-inheritance": True,
}
autodoc_typehints = "description"

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

html_theme = "furo"
html_title = "exposure_database"
html_static_path = ["_static"]
html_favicon = "_static/favicon.svg"
html_css_files = [
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap",
    "custom.css",
]
html_theme_options = {
    "sidebar_hide_name": False,
    "footer_icons": [
        {
            "name": "GitHub",
            "url": "https://github.com/GeomaticsCaminosUPM/exposure_database",
            "html": "GitHub",
            "class": "",
        },
    ],
    "light_css_variables": {
        "font-stack": "Inter, 'Helvetica Neue', Arial, sans-serif",
        "font-stack--monospace": "'JetBrains Mono', ui-monospace, monospace",
        "color-brand-primary": "#111111",
        "color-brand-content": "#B24A2A",
        "color-background-primary": "#ffffff",
        "color-background-secondary": "#fafafa",
        "color-foreground-primary": "#111111",
        "color-background-border": "#e6e6e6",
        "color-sidebar-background": "#ffffff",
        "color-sidebar-background-border": "#e6e6e6",
        "color-link": "#B24A2A",
        "color-link--hover": "#111111",
        "color-link-underline": "transparent",
        "color-link-underline--hover": "#111111",
    },
}

# nbsphinx: the notebook lives under examples/ and is never executed here.
nbsphinx_execute = "never"

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "geopandas": ("https://geopandas.org/en/stable/", None),
}

# Column reference: regenerate the widget data from exposure_database.columns on every build.
sys.path.insert(0, os.path.abspath("."))
import build_column_reference  # noqa: E402

build_column_reference.build()

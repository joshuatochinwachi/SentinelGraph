"""SentinelGraph CLI entrypoint."""

from __future__ import annotations

import typer

from sentinelgraph import __version__

app = typer.Typer(name="sg", help="SentinelGraph data engineering and intelligence CLI.")


@app.command()
def version() -> None:
    """Print the SentinelGraph version."""
    typer.echo(f"sentinelgraph {__version__}")

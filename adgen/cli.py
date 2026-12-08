"""Command-line entry point. Every command calls the same core functions as the MCP server."""

from __future__ import annotations

from pathlib import Path

import typer

from adgen.config import load_campaign, load_client

app = typer.Typer(no_args_is_help=True, add_completion=False)

CLIENTS_DIR = Path("clients")


@app.callback()
def main() -> None:
    """adgen: campaign idea to paused, live-ready Meta ads."""


@app.command()
def validate(
    client: str,
    campaign: str | None = typer.Argument(None, help="Also check this campaign."),
    clients_dir: Path = typer.Option(CLIENTS_DIR, help="Folder that holds the clients."),
) -> None:
    """Check brand.yaml, meta.yaml, catalog.csv (and a campaign) for a client."""
    c = load_client(clients_dir / client)
    issues = list(c.issues)
    if campaign and c.ok:
        _, more = load_campaign(c, campaign)
        issues += more
    for issue in issues:
        typer.echo(str(issue))
    errors = sum(i.level == "error" for i in issues)
    warnings = len(issues) - errors
    usable = sum(it.file is not None for it in c.catalog)
    typer.echo(
        f"\n{client}: {len(c.catalog)} models in catalogue, {usable} with a photo. "
        f"{errors} errors, {warnings} warnings."
    )
    raise typer.Exit(1 if errors else 0)


if __name__ == "__main__":
    app()

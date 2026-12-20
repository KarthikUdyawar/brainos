"""BrainOS CLI — brain status | vault index | search | doctor."""

from __future__ import annotations

import asyncio
from typing import Optional

import httpx
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(name="brain", help="BrainOS command-line interface")
console = Console()


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@app.command()
def status() -> None:
    """Show system status."""
    try:
        r = httpx.get("http://localhost:8000/health/dependencies", timeout=10)
        data = r.json()
        table = Table(title="BrainOS Status")
        table.add_column("Component")
        table.add_column("Status")
        table.add_column("Detail")
        for d in data.get("dependencies", []):
            table.add_row(d["name"], d["status"], d.get("detail") or "")
        console.print(table)
        console.print(f"Overall: [bold]{data.get('status')}[/bold]")
    except Exception as e:
        console.print(f"[red]Cannot reach API: {e}[/red]")


@app.command("doctor")
def doctor() -> None:
    """Run diagnostics."""
    status()
    try:
        r = httpx.get("http://localhost:8000/api/v1/vault/status", timeout=10)
        vault = r.json()
        console.print(f"\nVault connected: {vault.get('connected')}")
        console.print(f"Vault path: {vault.get('path')}")
        console.print(f"Markdown files: {vault.get('markdown_files')}")
    except Exception as e:
        console.print(f"[yellow]Vault check failed: {e}[/yellow]")


vault_app = typer.Typer(help="Vault operations")
app.add_typer(vault_app, name="vault")


@vault_app.command("index")
def vault_index() -> None:
    """Index the Obsidian vault."""
    console.print("Indexing vault...")
    try:
        r = httpx.post("http://localhost:8000/api/v1/vault/index", timeout=600)
        data = r.json()
        console.print(f"[green]Done:[/green] {data}")
    except Exception as e:
        console.print(f"[red]Index failed: {e}[/red]")


@vault_app.command("sync")
def vault_sync() -> None:
    """Alias for index (incremental)."""
    vault_index()


@app.command()
def search(query: str) -> None:
    """Search the knowledge base."""
    try:
        r = httpx.post(
            "http://localhost:8000/api/v1/search",
            json={"query": query, "top_k": 5, "mode": "hybrid"},
            timeout=60,
        )
        data = r.json()
        for i, res in enumerate(data.get("results", []), 1):
            console.print(f"\n[bold]{i}. {res.get('title')}[/bold] (score={res.get('score'):.3f})")
            console.print(f"   {res.get('source_path')}")
            console.print(f"   {res.get('snippet', '')[:200]}...")
    except Exception as e:
        console.print(f"[red]Search failed: {e}[/red]")


if __name__ == "__main__":
    app()

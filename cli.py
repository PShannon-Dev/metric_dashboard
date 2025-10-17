#!/usr/bin/env python3
"""
Metrics Dashboard CLI - Click-based command-line interface
"""
import click
from datetime import datetime
from rich.console import Console
from rich.table import Table
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import os
import sys

load_dotenv()

console = Console()

def get_engine():
    """Get database engine"""
    db_url = os.getenv('DATABASE_URL')
    if not db_url:
        console.print("[red]ERROR: DATABASE_URL not set in .env file[/red]")
        sys.exit(1)
    return create_engine(db_url, future=True)


@click.group()
def cli():
    """Metrics Dashboard CLI"""
    pass


@cli.command()
@click.argument('slug')
@click.argument('name')
@click.option('--unit', default='count', help='Unit type: count, usd, percent, hours, days, score')
@click.option('--aggregation', default='sum', help='Aggregation: sum, avg, max, min')
def add_metric(slug, name, unit, aggregation):
    """Add a new metric definition"""
    engine = get_engine()
    
    try:
        with engine.connect() as conn:
            result = conn.execute(
                text("""
                    INSERT INTO metrics.metrics (slug, name, unit, aggregation, active)
                    VALUES (:slug, :name, :unit, :aggregation, TRUE)
                    RETURNING id
                """),
                {"slug": slug, "name": name, "unit": unit, "aggregation": aggregation}
            )
            conn.commit()
            metric_id = result.fetchone()[0]
            console.print(f"[green]✓[/green] Created metric '{name}' (id={metric_id}, slug={slug})")
    except Exception as e:
        console.print(f"[red]ERROR:[/red] {e}")
        sys.exit(1)


@cli.command()
@click.argument('metric_slug')
@click.argument('scope')
@click.argument('target', type=float)
@click.argument('start')
@click.argument('end')
@click.option('--team-id', type=int, default=None, help='Team ID (for team scope)')
@click.option('--employee-id', type=int, default=None, help='Employee ID (for employee scope)')
def set_goal(metric_slug, scope, target, start, end, team_id, employee_id):
    """
    Set a goal for a metric.
    
    Examples:
      set-goal projects_submitted org 100 2025-10-01 2025-10-31
      set-goal projects_submitted team 50 2025-10-01 2025-10-31 --team-id 1
    """
    engine = get_engine()
    
    # Parse dates
    try:
        start_date = datetime.strptime(start, "%Y-%m-%d").date()
        end_date = datetime.strptime(end, "%Y-%m-%d").date()
    except ValueError:
        console.print("[red]ERROR:[/red] Dates must be in YYYY-MM-DD format")
        sys.exit(1)
    
    # Validate scope
    if scope not in ['org', 'team', 'employee']:
        console.print("[red]ERROR:[/red] Scope must be one of: org, team, employee")
        sys.exit(1)
    
    try:
        with engine.connect() as conn:
            # Get metric_id
            result = conn.execute(
                text("SELECT id FROM metrics.metrics WHERE slug = :slug"),
                {"slug": metric_slug}
            )
            row = result.fetchone()
            if not row:
                console.print(f"[red]ERROR:[/red] Metric '{metric_slug}' not found")
                sys.exit(1)
            metric_id = row[0]
            
            # Insert goal
            result = conn.execute(
                text("""
                    INSERT INTO metrics.goals 
                    (metric_id, scope, team_id, employee_id, target_value, start_date, end_date)
                    VALUES (:metric_id, :scope, :team_id, :employee_id, :target, :start_date, :end_date)
                    RETURNING id
                """),
                {
                    "metric_id": metric_id,
                    "scope": scope,
                    "team_id": team_id,
                    "employee_id": employee_id,
                    "target": target,
                    "start_date": start_date,
                    "end_date": end_date,
                }
            )
            conn.commit()
            goal_id = result.fetchone()[0]
            console.print(
                f"[green]✓[/green] Created {scope} goal (id={goal_id}) for '{metric_slug}': "
                f"target={target}, {start_date} to {end_date}"
            )
    except Exception as e:
        console.print(f"[red]ERROR:[/red] {e}")
        sys.exit(1)


@cli.command()
@click.argument('metric_slug')
@click.argument('date_str')
@click.argument('value', type=float)
@click.option('--team-id', type=int, default=None, help='Team ID')
@click.option('--employee-id', type=int, default=None, help='Employee ID')
def add_value(metric_slug, date_str, value, team_id, employee_id):
    """
    Add a value observation for a metric.
    
    Example:
      add-value projects_submitted 2025-10-17 5
    """
    engine = get_engine()
    
    # Parse date
    try:
        observed_at = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        console.print("[red]ERROR:[/red] Date must be in YYYY-MM-DD format")
        sys.exit(1)
    
    try:
        with engine.connect() as conn:
            # Get metric_id
            result = conn.execute(
                text("SELECT id FROM metrics.metrics WHERE slug = :slug"),
                {"slug": metric_slug}
            )
            row = result.fetchone()
            if not row:
                console.print(f"[red]ERROR:[/red] Metric '{metric_slug}' not found")
                sys.exit(1)
            metric_id = row[0]
            
            # Insert value
            result = conn.execute(
                text("""
                    INSERT INTO metrics.values 
                    (metric_id, observed_at, value, team_id, employee_id, source)
                    VALUES (:metric_id, :observed_at, :value, :team_id, :employee_id, 'manual')
                    RETURNING id
                """),
                {
                    "metric_id": metric_id,
                    "observed_at": observed_at,
                    "value": value,
                    "team_id": team_id,
                    "employee_id": employee_id,
                }
            )
            conn.commit()
            value_id = result.fetchone()[0]
            console.print(
                f"[green]✓[/green] Recorded value (id={value_id}) for '{metric_slug}' "
                f"on {observed_at}: {value}"
            )
    except Exception as e:
        console.print(f"[red]ERROR:[/red] {e}")
        sys.exit(1)


@cli.command()
def status():
    """Show current goal progress for all active goals"""
    engine = get_engine()
    
    try:
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT 
                    metric_slug,
                    metric_name,
                    scope,
                    actual_value,
                    target_value,
                    pct_to_goal,
                    remaining,
                    days_remaining,
                    unit
                FROM metrics.goal_progress_v
                ORDER BY metric_slug, scope
            """))
            
            rows = result.fetchall()
            
            if not rows:
                console.print("[yellow]No active goals found.[/yellow]")
                return
            
            table = Table(title="Goal Progress (Active Goals)", show_header=True, header_style="bold magenta")
            table.add_column("Metric", style="cyan")
            table.add_column("Scope", style="green")
            table.add_column("Actual", justify="right")
            table.add_column("Target", justify="right")
            table.add_column("Progress", justify="right")
            table.add_column("Remaining", justify="right")
            table.add_column("Days Left", justify="right")
            
            for row in rows:
                metric_slug, metric_name, scope, actual, target, pct, remaining, days_left, unit = row
                
                # Format progress with color
                if pct >= 100:
                    pct_str = f"[green]{pct:.1f}%[/green]"
                elif pct >= 75:
                    pct_str = f"[yellow]{pct:.1f}%[/yellow]"
                else:
                    pct_str = f"[red]{pct:.1f}%[/red]"
                
                table.add_row(
                    f"{metric_slug}\n[dim]{metric_name}[/dim]",
                    scope,
                    f"{actual:.1f}",
                    f"{target:.1f}",
                    pct_str,
                    f"{remaining:.1f}",
                    str(days_left),
                )
            
            console.print(table)
            
    except Exception as e:
        console.print(f"[red]ERROR:[/red] {e}")
        sys.exit(1)


if __name__ == "__main__":
    cli()
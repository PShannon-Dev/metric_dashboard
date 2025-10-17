#!/usr/bin/env python3
"""
Management script for database operations and running the app
"""
import os
import sys
import typer
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

app = typer.Typer(help="Metrics Dashboard Management")


def get_db_url():
    """Get database URL from environment"""
    db_url = os.getenv('DATABASE_URL')
    if not db_url:
        typer.echo("ERROR: DATABASE_URL not set in .env file", err=True)
        sys.exit(1)
    return db_url


@app.command()
def db_init():
    """Initialize the database schema"""
    typer.echo("Initializing database schema...")
    
    db_url = get_db_url()
    engine = create_engine(db_url, future=True)
    
    try:
        # Read and execute schema.sql
        with open('schema.sql', 'r') as f:
            schema_sql = f.read()
        
        with engine.connect() as conn:
            # Execute in a transaction
            for statement in schema_sql.split(';'):
                statement = statement.strip()
                if statement:
                    conn.execute(text(statement))
            conn.commit()
        
        typer.echo("✓ Database schema initialized successfully")
    except Exception as e:
        typer.echo(f"ERROR: {e}", err=True)
        sys.exit(1)


@app.command()
def seed():
    """Seed the database with sample data"""
    typer.echo("Seeding database...")
    
    db_url = get_db_url()
    engine = create_engine(db_url, future=True)
    
    try:
        # Read and execute seed.sql
        with open('seed.sql', 'r') as f:
            seed_sql = f.read()
        
        with engine.connect() as conn:
            for statement in seed_sql.split(';'):
                statement = statement.strip()
                if statement:
                    conn.execute(text(statement))
            conn.commit()
        
        typer.echo("✓ Database seeded successfully")
    except Exception as e:
        typer.echo(f"ERROR: {e}", err=True)
        sys.exit(1)


@app.command()
def run(host: str = "127.0.0.1", port: int = 5000):
    """Run the Flask development server"""
    from app import create_app
    
    typer.echo(f"Starting Flask app on http://{host}:{port}")
    flask_app = create_app('development')
    flask_app.run(host=host, port=port, debug=True)


if __name__ == "__main__":
    app()
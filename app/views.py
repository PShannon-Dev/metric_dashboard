"""View blueprints for rendering pages"""
from flask import Blueprint, render_template
from sqlalchemy import text
from app import db

views_bp = Blueprint('views', __name__)


@views_bp.route('/')
def dashboard():
    """Render the main dashboard page"""
    # Fetch goal progress from the view
    query = text("""
        SELECT 
            metric_slug,
            metric_name,
            scope,
            unit,
            actual_value,
            target_value,
            pct_to_goal,
            remaining,
            days_remaining
        FROM metrics.goal_progress_v
        ORDER BY metric_slug, scope
    """)
    
    result = db.session.execute(query)
    goals = []
    
    for row in result:
        goals.append({
            'metric_slug': row.metric_slug,
            'metric_name': row.metric_name,
            'scope': row.scope,
            'unit': row.unit,
            'actual': float(row.actual_value),
            'target': float(row.target_value),
            'pct_to_goal': float(row.pct_to_goal),
            'remaining': float(row.remaining),
            'days_remaining': row.days_remaining,
        })
    
    return render_template('dashboard.html', goals=goals)
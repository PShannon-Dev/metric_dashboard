"""API blueprints for JSON endpoints"""
from flask import Blueprint, jsonify
from sqlalchemy import text
from app import db

api_bp = Blueprint('api', __name__)


@api_bp.route('/metrics', methods=['GET'])
def get_metrics():
    """Get all active metrics"""
    query = text("""
        SELECT id, slug, name, unit, aggregation, active
        FROM metrics.metrics
        WHERE active = TRUE
        ORDER BY slug
    """)
    
    result = db.session.execute(query)
    metrics = []
    
    for row in result:
        metrics.append({
            'id': row.id,
            'slug': row.slug,
            'name': row.name,
            'unit': row.unit,
            'aggregation': row.aggregation,
            'active': row.active,
        })
    
    return jsonify(metrics)


@api_bp.route('/progress', methods=['GET'])
def get_progress():
    """Get goal progress for all active goals"""
    query = text("""
        SELECT 
            goal_id,
            metric_slug,
            metric_name,
            unit,
            aggregation,
            scope,
            team_id,
            employee_id,
            target_value,
            start_date,
            end_date,
            actual_value,
            pct_to_goal,
            remaining,
            days_remaining
        FROM metrics.goal_progress_v
        ORDER BY metric_slug, scope
    """)
    
    result = db.session.execute(query)
    progress = []
    
    for row in result:
        progress.append({
            'goal_id': row.goal_id,
            'metric_slug': row.metric_slug,
            'metric_name': row.metric_name,
            'unit': row.unit,
            'aggregation': row.aggregation,
            'scope': row.scope,
            'team_id': row.team_id,
            'employee_id': row.employee_id,
            'target_value': float(row.target_value),
            'start_date': row.start_date.isoformat(),
            'end_date': row.end_date.isoformat(),
            'actual_value': float(row.actual_value),
            'pct_to_goal': float(row.pct_to_goal),
            'remaining': float(row.remaining),
            'days_remaining': row.days_remaining,
        })
    
    return jsonify(progress)
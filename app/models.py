"""SQLAlchemy models for the metrics schema"""
from app import db
from datetime import datetime


class Metric(db.Model):
    """Metrics definition"""
    __tablename__ = 'metrics'
    __table_args__ = {'schema': 'metrics'}
    
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    unit = db.Column(db.String(50), nullable=False, default='count')
    aggregation = db.Column(db.String(20), nullable=False, default='sum')
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    goals = db.relationship('Goal', back_populates='metric', cascade='all, delete-orphan')
    values = db.relationship('Value', back_populates='metric', cascade='all, delete-orphan')


class Team(db.Model):
    """Teams lookup"""
    __tablename__ = 'teams'
    __table_args__ = {'schema': 'metrics'}
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    employees = db.relationship('Employee', back_populates='team')


class Employee(db.Model):
    """Employees lookup"""
    __tablename__ = 'employees'
    __table_args__ = {'schema': 'metrics'}
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True)
    team_id = db.Column(db.Integer, db.ForeignKey('metrics.teams.id'))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    team = db.relationship('Team', back_populates='employees')


class Goal(db.Model):
    """Goals for metrics"""
    __tablename__ = 'goals'
    __table_args__ = {'schema': 'metrics'}
    
    id = db.Column(db.Integer, primary_key=True)
    metric_id = db.Column(db.Integer, db.ForeignKey('metrics.metrics.id'), nullable=False)
    scope = db.Column(db.String(20), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('metrics.teams.id'))
    employee_id = db.Column(db.Integer, db.ForeignKey('metrics.employees.id'))
    target_value = db.Column(db.Numeric(18, 4), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    metric = db.relationship('Metric', back_populates='goals')


class Value(db.Model):
    """Metric values (observations)"""
    __tablename__ = 'values'
    __table_args__ = {'schema': 'metrics'}
    
    id = db.Column(db.Integer, primary_key=True)
    metric_id = db.Column(db.Integer, db.ForeignKey('metrics.metrics.id'), nullable=False)
    observed_at = db.Column(db.Date, nullable=False)
    value = db.Column(db.Numeric(18, 4), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('metrics.teams.id'))
    employee_id = db.Column(db.Integer, db.ForeignKey('metrics.employees.id'))
    source = db.Column(db.String(50), nullable=False, default='manual')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    metric = db.relationship('Metric', back_populates='values')
-- Create schema
CREATE SCHEMA IF NOT EXISTS metrics;

-- Enable btree_gist extension for date range exclusion constraints
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- Teams lookup table (future-proofing)
CREATE TABLE IF NOT EXISTS metrics.teams (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Employees lookup table (future-proofing)
CREATE TABLE IF NOT EXISTS metrics.employees (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE,
    team_id INTEGER REFERENCES metrics.teams(id),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Metrics definition table
CREATE TABLE IF NOT EXISTS metrics.metrics (
    id SERIAL PRIMARY KEY,
    slug VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    unit VARCHAR(50) NOT NULL DEFAULT 'count',
    aggregation VARCHAR(20) NOT NULL DEFAULT 'sum',
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_unit CHECK (unit IN ('count', 'usd', 'percent', 'hours', 'days', 'score')),
    CONSTRAINT valid_aggregation CHECK (aggregation IN ('sum', 'avg', 'max', 'min'))
);

CREATE INDEX IF NOT EXISTS idx_metrics_slug ON metrics.metrics(slug);
CREATE INDEX IF NOT EXISTS idx_metrics_active ON metrics.metrics(active);

-- Goals table
CREATE TABLE IF NOT EXISTS metrics.goals (
    id SERIAL PRIMARY KEY,
    metric_id INTEGER NOT NULL REFERENCES metrics.metrics(id) ON DELETE CASCADE,
    scope VARCHAR(20) NOT NULL,
    team_id INTEGER REFERENCES metrics.teams(id),
    employee_id INTEGER REFERENCES metrics.employees(id),
    target_value NUMERIC(18, 4) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT valid_scope CHECK (scope IN ('org', 'team', 'employee')),
    CONSTRAINT valid_date_range CHECK (end_date >= start_date),
    -- XOR constraint: org scope = no team/employee, team scope = team_id only, employee scope = employee_id only
    CONSTRAINT scope_xor CHECK (
        (scope = 'org' AND team_id IS NULL AND employee_id IS NULL) OR
        (scope = 'team' AND team_id IS NOT NULL AND employee_id IS NULL) OR
        (scope = 'employee' AND employee_id IS NOT NULL AND team_id IS NULL)
    )
);

-- Create UNIQUE INDEX using COALESCE for nullable columns
CREATE UNIQUE INDEX IF NOT EXISTS goals_identity_uniq 
ON metrics.goals (
    metric_id, 
    scope, 
    COALESCE(team_id, -1), 
    COALESCE(employee_id, -1), 
    start_date, 
    end_date
);

-- Create EXCLUDE constraint for overlapping date ranges
-- This prevents two goals for the same metric/scope/entity from having overlapping time periods
ALTER TABLE metrics.goals DROP CONSTRAINT IF EXISTS goals_no_date_overlap;
ALTER TABLE metrics.goals ADD CONSTRAINT goals_no_date_overlap 
EXCLUDE USING gist (
    metric_id WITH =,
    scope WITH =,
    (COALESCE(team_id, -1)) WITH =,
    (COALESCE(employee_id, -1)) WITH =,
    daterange(start_date, end_date, '[]') WITH &&
);

CREATE INDEX IF NOT EXISTS idx_goals_metric ON metrics.goals(metric_id);
CREATE INDEX IF NOT EXISTS idx_goals_dates ON metrics.goals(start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_goals_active ON metrics.goals(metric_id, start_date, end_date);

-- Values table (manual data entry)
CREATE TABLE IF NOT EXISTS metrics.values (
    id SERIAL PRIMARY KEY,
    metric_id INTEGER NOT NULL REFERENCES metrics.metrics(id) ON DELETE CASCADE,
    observed_at DATE NOT NULL,
    value NUMERIC(18, 4) NOT NULL,
    team_id INTEGER REFERENCES metrics.teams(id),
    employee_id INTEGER REFERENCES metrics.employees(id),
    source VARCHAR(50) NOT NULL DEFAULT 'manual',
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_values_metric_date ON metrics.values(metric_id, observed_at);
CREATE INDEX IF NOT EXISTS idx_values_team ON metrics.values(team_id) WHERE team_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_values_employee ON metrics.values(employee_id) WHERE employee_id IS NOT NULL;

-- Goal Progress View
-- Computes actual vs target for currently active goals (today is within [start_date, end_date])
CREATE OR REPLACE VIEW metrics.goal_progress_v AS
SELECT 
    g.id AS goal_id,
    m.slug AS metric_slug,
    m.name AS metric_name,
    m.unit,
    m.aggregation,
    g.scope,
    g.team_id,
    g.employee_id,
    g.target_value,
    g.start_date,
    g.end_date,
    -- Calculate actual value based on aggregation type
    COALESCE(
        CASE m.aggregation
            WHEN 'sum' THEN SUM(v.value)
            WHEN 'avg' THEN AVG(v.value)
            WHEN 'max' THEN MAX(v.value)
            WHEN 'min' THEN MIN(v.value)
        END,
        0
    ) AS actual_value,
    -- Calculate progress percentage
    CASE 
        WHEN g.target_value > 0 THEN 
            ROUND(
                (COALESCE(
                    CASE m.aggregation
                        WHEN 'sum' THEN SUM(v.value)
                        WHEN 'avg' THEN AVG(v.value)
                        WHEN 'max' THEN MAX(v.value)
                        WHEN 'min' THEN MIN(v.value)
                    END,
                    0
                ) / g.target_value * 100), 2
            )
        ELSE 0
    END AS pct_to_goal,
    -- Remaining to goal
    g.target_value - COALESCE(
        CASE m.aggregation
            WHEN 'sum' THEN SUM(v.value)
            WHEN 'avg' THEN AVG(v.value)
            WHEN 'max' THEN MAX(v.value)
            WHEN 'min' THEN MIN(v.value)
        END,
        0
    ) AS remaining,
    -- Days remaining in goal period
    (g.end_date - CURRENT_DATE) AS days_remaining
FROM metrics.goals g
JOIN metrics.metrics m ON g.metric_id = m.id
LEFT JOIN metrics.values v ON (
    v.metric_id = g.metric_id 
    AND v.observed_at BETWEEN g.start_date AND g.end_date
    AND (g.team_id IS NULL OR v.team_id = g.team_id)
    AND (g.employee_id IS NULL OR v.employee_id = g.employee_id)
)
WHERE 
    m.active = TRUE
    AND g.start_date <= CURRENT_DATE 
    AND g.end_date >= CURRENT_DATE
GROUP BY 
    g.id, m.slug, m.name, m.unit, m.aggregation, 
    g.scope, g.team_id, g.employee_id, 
    g.target_value, g.start_date, g.end_date
ORDER BY m.slug, g.scope;
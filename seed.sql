-- Insert example metric
INSERT INTO metrics.metrics (slug, name, unit, aggregation, active)
VALUES ('projects_submitted', 'Projects Submitted', 'count', 'sum', TRUE)
ON CONFLICT (slug) DO NOTHING;

-- Insert an org-level goal for the current month
INSERT INTO metrics.goals (metric_id, scope, target_value, start_date, end_date)
SELECT 
    m.id,
    'org',
    100,
    DATE_TRUNC('month', CURRENT_DATE)::DATE,
    (DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month - 1 day')::DATE
FROM metrics.metrics m
WHERE m.slug = 'projects_submitted'
ON CONFLICT DO NOTHING;

-- Insert a sample value for today
INSERT INTO metrics.values (metric_id, observed_at, value, source)
SELECT 
    m.id,
    CURRENT_DATE,
    5,
    'manual'
FROM metrics.metrics m
WHERE m.slug = 'projects_submitted'
ON CONFLICT DO NOTHING;
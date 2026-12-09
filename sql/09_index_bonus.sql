USE course_performance_final;

-- Bonus: index on the big table (AssessmentScore, 600+ rows)
-- Question: which scores are 90 or higher? (used for the honour list)

-- 1) BEFORE: no index on score -> full table scan (type = ALL)
EXPLAIN
SELECT enrollment_id, assessment_id, score
FROM AssessmentScore
WHERE score >= 90;

-- 2) add the index
CREATE INDEX idx_assessmentscore_score ON AssessmentScore (score);

-- 3) AFTER: range scan on the index (type = range), far fewer rows
EXPLAIN
SELECT enrollment_id, assessment_id, score
FROM AssessmentScore
WHERE score >= 90;

-- to repeat the test: DROP INDEX idx_assessmentscore_score ON AssessmentScore;

-- The feedback table (contract C3, ADR-008). This file is the one definition of the table.
-- Owner: the submission API (U2). Reader: the analytics API (U3).
-- Run by `python -m app.create_schema` in submission-api/ and loaded by both test suites.
-- CREATE TABLE IF NOT EXISTS: running it again leaves an existing table and its rows unchanged.
-- The rating CHECK needs MySQL 8.0.16 or newer.
CREATE TABLE IF NOT EXISTS feedback (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    product VARCHAR(100) NOT NULL,
    product_key VARCHAR(300) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    email VARCHAR(254) NOT NULL,
    comment VARCHAR(1000) NOT NULL,
    rating TINYINT NOT NULL,
    created_at DATETIME(6) NOT NULL,
    INDEX idx_feedback_product_key (product_key),
    CONSTRAINT chk_feedback_rating CHECK (rating BETWEEN 1 AND 5)
) DEFAULT CHARACTER SET utf8mb4;

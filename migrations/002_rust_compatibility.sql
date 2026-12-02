-- Migration: Rust Bot Compatibility
-- Date: 2025-11-07 / Updated: 2025-11-08
-- Description: Add missing columns and convert timestamp types for Rust bot compatibility

-- ============================================================================
-- PHASE 1: Add missing columns
-- ============================================================================

-- Add onboarding_completed column for tracking user onboarding status
ALTER TABLE users ADD COLUMN IF NOT EXISTS onboarding_completed BOOLEAN DEFAULT false;

-- Set onboarding_completed for existing users who have completed onboarding
UPDATE users SET onboarding_completed = true WHERE display_name IS NOT NULL AND gender IS NOT NULL;

-- ============================================================================
-- PHASE 2: Convert TIMESTAMP to TIMESTAMPTZ for proper timezone handling
-- ============================================================================
-- Rust's chrono::DateTime<Utc> requires TIMESTAMPTZ, not TIMESTAMP

-- Users table
ALTER TABLE users ALTER COLUMN created_at TYPE TIMESTAMPTZ USING created_at AT TIME ZONE 'UTC';
ALTER TABLE users ALTER COLUMN updated_at TYPE TIMESTAMPTZ USING updated_at AT TIME ZONE 'UTC';
ALTER TABLE users ALTER COLUMN last_daily_reading TYPE TIMESTAMPTZ USING last_daily_reading AT TIME ZONE 'UTC';
ALTER TABLE users ALTER COLUMN premium_until TYPE TIMESTAMPTZ USING premium_until AT TIME ZONE 'UTC';

-- Readings table
ALTER TABLE readings ALTER COLUMN created_at TYPE TIMESTAMPTZ USING created_at AT TIME ZONE 'UTC';

-- User messages table
ALTER TABLE user_messages ALTER COLUMN created_at TYPE TIMESTAMPTZ USING created_at AT TIME ZONE 'UTC';

-- ============================================================================
-- NOTES
-- ============================================================================
-- The Rust code uses field name mappings via #[sqlx(rename = "...")] to handle:
-- - last_reading_date (Rust) -> last_daily_reading (DB)
-- - Reading.reading_id (Rust) -> readings.reading_id (DB)
-- - Reading.telegram_id (Rust) -> readings.user_id (DB, requires JOIN with users table)
-- - Reading.timestamp (Rust) -> readings.created_at (DB)

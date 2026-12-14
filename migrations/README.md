# Database Migrations

This directory contains SQL migration scripts for the ValTarobot database.

## Migration History

### 002_rust_compatibility.sql (2025-11-07)
**Purpose**: Add Rust bot compatibility to the existing database schema.

**Changes**:
- Added `onboarding_completed` column to `users` table for tracking user onboarding status
- Converted all `TIMESTAMP` columns to `TIMESTAMPTZ` for proper timezone handling
  - `users.created_at`, `users.updated_at`, `users.last_daily_reading`, `users.premium_until`
  - `readings.created_at`
  - `user_messages.created_at`

**Why**: The Rust bot uses `chrono::DateTime<Utc>` which requires `TIMESTAMPTZ` in PostgreSQL, not `TIMESTAMP`.

## Running Migrations

To apply migrations manually:

```bash
PGPASSWORD=your_password psql -h localhost -U tarobot -d tarobot -f migrations/002_rust_compatibility.sql
```

Or to run all migrations:

```bash
for file in migrations/*.sql; do
  echo "Running $file..."
  PGPASSWORD=your_password psql -h localhost -U tarobot -d tarobot -f "$file"
done
```

## Creating New Migrations

1. Create a new file with naming convention: `NNN_description.sql`
2. Add SQL commands with comments explaining the changes
3. Update this README with migration details
4. Test the migration on a development database first

## Notes

- Always use `IF NOT EXISTS` and `IF EXISTS` clauses where possible
- Always include rollback instructions in comments
- Test migrations on a backup before applying to production

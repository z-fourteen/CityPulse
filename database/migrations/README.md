# CityPulse Database Migrations

Use this directory for database changes that must preserve existing data.

Do not rerun `database/schema.sql` when you only need to change an existing
database, because that file drops and recreates application tables.

Recommended workflow:

1. Back up the database.

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\backup_db.ps1
   ```

2. Add a numbered migration file.

   Example:

   ```text
   database/migrations/001_add_route_difficulty.sql
   ```

3. Write only incremental SQL in the migration.

   ```sql
   USE `CityPulse`;

   ALTER TABLE `Route`
       ADD COLUMN `difficulty` ENUM('easy', 'medium', 'hard') NOT NULL DEFAULT 'easy';
   ```

4. Apply the migration.

   ```powershell
   Get-Content database\migrations\001_add_route_difficulty.sql -Encoding UTF8 |
       mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
   ```

Keep migrations small and focused. Prefer `ALTER TABLE`, `CREATE INDEX`, and
data-fix `UPDATE` statements over destructive table rebuilds.

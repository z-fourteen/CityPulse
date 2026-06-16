-- Initialize the CityPulse database.
--
-- WARNING: this is not a data-preserving migration script.
-- This recreates the application tables because database/schema.sql contains
-- DROP TABLE IF EXISTS statements. Use it for first setup or development
-- rebuilds, not for preserving production/user data.
-- Back up first if you care about the current data:
--   powershell -ExecutionPolicy Bypass -File scripts\backup_db.ps1
--
-- Run this file from the project root:
--   Get-Content scripts\init_db.sql -Encoding UTF8 |
--       mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
--
-- In cmd.exe or Git Bash, this also works:
--   mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4 < scripts/init_db.sql
--
-- This script intentionally creates/selects the database before loading the
-- schema files. Without this step, the backend will fail with:
--   ERROR 1049 (42000): Unknown database 'citypulse'
--
CREATE DATABASE IF NOT EXISTS `CityPulse`
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE `CityPulse`;

SOURCE database/schema.sql;
SOURCE database/indexes.sql;
SOURCE database/views.sql;
SOURCE database/seed.sql;
SOURCE database/city_seed.sql;

SHOW TABLES;

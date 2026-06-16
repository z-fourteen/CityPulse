-- Reset the CityPulse database during development.
--
-- WARNING: this drops the whole CityPulse database and all data inside it.
-- Back up first if you care about the current data:
--   powershell -ExecutionPolicy Bypass -File scripts\backup_db.ps1
--
-- Run this file from the project root:
--   Get-Content scripts\reset_db.sql -Encoding UTF8 |
--       mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
--
-- In cmd.exe or Git Bash, this also works:
--   mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4 < scripts/reset_db.sql

DROP DATABASE IF EXISTS `CityPulse`;

CREATE DATABASE `CityPulse`
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE `CityPulse`;

SOURCE database/schema.sql;
SOURCE database/indexes.sql;
SOURCE database/views.sql;
SOURCE database/seed.sql;
SOURCE database/city_seed.sql;

SHOW TABLES;

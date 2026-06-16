USE `CityPulse`;

-- ============================================================================
-- Migration 004: Add unique constraint on (city_name, province) for the City table
--
-- Prevents duplicate city entries from being inserted at the database level.
-- The index name `uq_city_province` stands for "unique constraint city province".
-- ============================================================================

SET NAMES utf8mb4;

SET @has_uq_city_province := (
    SELECT COUNT(*)
    FROM `information_schema`.`STATISTICS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'City'
      AND `INDEX_NAME` = 'uq_city_province'
);

SET @add_uq_sql := IF(
    @has_uq_city_province = 0,
    'ALTER TABLE `City` ADD UNIQUE INDEX `uq_city_province` (`city_name`, `province`)',
    'SELECT ''uq_city_province already exists'''
);

PREPARE add_uq_stmt FROM @add_uq_sql;
EXECUTE add_uq_stmt;
DEALLOCATE PREPARE add_uq_stmt;
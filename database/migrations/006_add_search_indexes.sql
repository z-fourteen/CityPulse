USE `CityPulse`;

SET NAMES utf8mb4;

-- ============================================================================
-- Migration 006: Add route and POI search indexes.
--
-- These indexes support database-backed keyword search without changing the
-- normal homepage listing path.
-- ============================================================================

SET @has_idx_route_status_update := (
    SELECT COUNT(*)
    FROM `information_schema`.`STATISTICS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'Route'
      AND `INDEX_NAME` = 'idx_route_status_update'
);

SET @sql := IF(
    @has_idx_route_status_update = 0,
    'CREATE INDEX `idx_route_status_update` ON `Route` (`status`, `update_time`, `route_id`)',
    'SELECT ''idx_route_status_update already exists'''
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @has_idx_route_status_city_update := (
    SELECT COUNT(*)
    FROM `information_schema`.`STATISTICS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'Route'
      AND `INDEX_NAME` = 'idx_route_status_city_update'
);

SET @sql := IF(
    @has_idx_route_status_city_update = 0,
    'CREATE INDEX `idx_route_status_city_update` ON `Route` (`status`, `city_id`, `update_time`, `route_id`)',
    'SELECT ''idx_route_status_city_update already exists'''
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @has_idx_route_status_theme_update := (
    SELECT COUNT(*)
    FROM `information_schema`.`STATISTICS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'Route'
      AND `INDEX_NAME` = 'idx_route_status_theme_update'
);

SET @sql := IF(
    @has_idx_route_status_theme_update = 0,
    'CREATE INDEX `idx_route_status_theme_update` ON `Route` (`status`, `theme_id`, `update_time`, `route_id`)',
    'SELECT ''idx_route_status_theme_update already exists'''
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @has_idx_poi_name_city := (
    SELECT COUNT(*)
    FROM `information_schema`.`STATISTICS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'POI'
      AND `INDEX_NAME` = 'idx_poi_name_city'
);

SET @sql := IF(
    @has_idx_poi_name_city = 0,
    'CREATE INDEX `idx_poi_name_city` ON `POI` (`poi_name`, `city_id`)',
    'SELECT ''idx_poi_name_city already exists'''
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SET @has_idx_route_poi_poi_route := (
    SELECT COUNT(*)
    FROM `information_schema`.`STATISTICS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'Route_POI'
      AND `INDEX_NAME` = 'idx_route_poi_poi_route'
);

SET @sql := IF(
    @has_idx_route_poi_poi_route = 0,
    'CREATE INDEX `idx_route_poi_poi_route` ON `Route_POI` (`poi_id`, `route_id`)',
    'SELECT ''idx_route_poi_poi_route already exists'''
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

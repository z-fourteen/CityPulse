USE `CityPulse`;

SET NAMES utf8mb4;

SET @has_city_initial := (
    SELECT COUNT(*)
    FROM `information_schema`.`COLUMNS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'City'
      AND `COLUMN_NAME` = 'pinyin_initial'
);

SET @add_city_initial_sql := IF(
    @has_city_initial = 0,
    'ALTER TABLE `City` ADD COLUMN `pinyin_initial` CHAR(1) NULL AFTER `region`',
    'SELECT ''City.pinyin_initial already exists'''
);

PREPARE add_city_initial_stmt FROM @add_city_initial_sql;
EXECUTE add_city_initial_stmt;
DEALLOCATE PREPARE add_city_initial_stmt;

SET @has_city_initial_index := (
    SELECT COUNT(*)
    FROM `information_schema`.`STATISTICS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'City'
      AND `INDEX_NAME` = 'idx_city_initial_name'
);

SET @add_city_initial_index_sql := IF(
    @has_city_initial_index = 0,
    'CREATE INDEX `idx_city_initial_name` ON `City` (`pinyin_initial`, `city_name`)',
    'SELECT ''idx_city_initial_name already exists'''
);

PREPARE add_city_initial_index_stmt FROM @add_city_initial_index_sql;
EXECUTE add_city_initial_index_stmt;
DEALLOCATE PREPARE add_city_initial_index_stmt;

SOURCE database/city_seed.sql;

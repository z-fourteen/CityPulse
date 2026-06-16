USE `CityPulse`;

SET NAMES utf8mb4;

SET @has_requested_theme_name := (
    SELECT COUNT(*)
    FROM `information_schema`.`COLUMNS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'Route'
      AND `COLUMN_NAME` = 'requested_theme_name'
);

SET @route_theme_is_nullable := (
    SELECT COUNT(*)
    FROM `information_schema`.`COLUMNS`
    WHERE `TABLE_SCHEMA` = DATABASE()
      AND `TABLE_NAME` = 'Route'
      AND `COLUMN_NAME` = 'theme_id'
      AND `IS_NULLABLE` = 'YES'
);

SET @alter_route_sql := IF(
    @has_requested_theme_name = 0,
    'ALTER TABLE `Route` MODIFY COLUMN `theme_id` INT NULL, ADD COLUMN `requested_theme_name` VARCHAR(50) NULL AFTER `theme_id`',
    IF(
        @route_theme_is_nullable = 0,
        'ALTER TABLE `Route` MODIFY COLUMN `theme_id` INT NULL',
        'SELECT ''Route publish extension columns already applied'''
    )
);

PREPARE alter_route_stmt FROM @alter_route_sql;
EXECUTE alter_route_stmt;
DEALLOCATE PREPARE alter_route_stmt;

SET @discovery_name := CONVERT(UNHEX('E794A8E688B7E58F91E78EB0') USING utf8mb4);
SET @discovery_desc := CONVERT(
    UNHEX('E794A8E688B7E9809AE8BF87E59CB0E59BEEE6909CE7B4A2E68896E98089E782B9E5908EE9A696E6ACA1E8A1A5E58585E585A5E5BA93E79A84E59CB0E782B9E38082')
    USING utf8mb4
);

UPDATE `Category`
SET
    `category_name` = @discovery_name,
    `category_description` = @discovery_desc
WHERE `icon_path` = '/icons/discovery.svg'
  AND `category_name` COLLATE utf8mb4_unicode_ci = '????' COLLATE utf8mb4_unicode_ci;

INSERT INTO `Category` (`category_name`, `category_description`, `icon_path`)
SELECT
    @discovery_name,
    @discovery_desc,
    '/icons/discovery.svg'
WHERE NOT EXISTS (
    SELECT 1
    FROM `Category`
    WHERE `category_name` COLLATE utf8mb4_unicode_ci = @discovery_name COLLATE utf8mb4_unicode_ci
);

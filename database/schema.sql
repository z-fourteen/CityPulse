-- CITYWALK database schema.
-- Target database: MySQL 8.0+

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `Route_View_Log`;
DROP TABLE IF EXISTS `Route_Stats_Cache`;
DROP TABLE IF EXISTS `User_Collection`;
DROP TABLE IF EXISTS `Review`;
DROP TABLE IF EXISTS `Route_POI`;
DROP TABLE IF EXISTS `POI_Detail`;
DROP TABLE IF EXISTS `Route_Detail`;
DROP TABLE IF EXISTS `POI`;
DROP TABLE IF EXISTS `Route`;
DROP TABLE IF EXISTS `City`;
DROP TABLE IF EXISTS `Category`;
DROP TABLE IF EXISTS `Theme`;
DROP TABLE IF EXISTS `User`;

SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE `User` (
    `user_id` INT NOT NULL AUTO_INCREMENT,
    `username` VARCHAR(50) NOT NULL,
    `password` VARCHAR(255) NOT NULL,
    `phone_number` VARCHAR(100) NOT NULL,
    `avatar_url` VARCHAR(255) NULL,
    `role` ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    `register_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `last_login` TIMESTAMP NULL DEFAULT NULL,
    PRIMARY KEY (`user_id`),
    CONSTRAINT `chk_user_phone_number` CHECK (`phone_number` REGEXP '^1[3-9][0-9]{9}$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Theme` (
    `theme_id` INT NOT NULL AUTO_INCREMENT,
    `theme_name` VARCHAR(50) NOT NULL,
    `theme_description` VARCHAR(200) NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`theme_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Category` (
    `category_id` INT NOT NULL AUTO_INCREMENT,
    `category_name` VARCHAR(50) NOT NULL,
    `category_description` VARCHAR(200) NULL,
    `icon_path` VARCHAR(255) NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`category_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `City` (
    `city_id` INT NOT NULL AUTO_INCREMENT,
    `city_name` VARCHAR(50) NOT NULL,
    `province` VARCHAR(50) NOT NULL,
    `region` VARCHAR(50) NULL,
    `pinyin_initial` CHAR(1) NULL,
    `latitude` DECIMAL(10,8) NOT NULL,
    `longitude` DECIMAL(11,8) NOT NULL,
    `description` TEXT NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`city_id`),
    CONSTRAINT `chk_city_latitude` CHECK (`latitude` BETWEEN -90 AND 90),
    CONSTRAINT `chk_city_longitude` CHECK (`longitude` BETWEEN -180 AND 180)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Route` (
    `route_id` INT NOT NULL AUTO_INCREMENT,
    `route_name` VARCHAR(100) NOT NULL,
    `theme_id` INT NOT NULL,
    `city_id` INT NOT NULL,
    `description` TEXT NULL,
    `cover_image_url` VARCHAR(255) NULL,
    `creator_id` INT NOT NULL,
    `status` ENUM('draft', 'pending', 'published', 'archived') NOT NULL DEFAULT 'draft',
    `create_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `update_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    `total_distance` DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    `estimated_duration` INT NOT NULL DEFAULT 0,
    PRIMARY KEY (`route_id`),
    CONSTRAINT `fk_route_theme` FOREIGN KEY (`theme_id`) REFERENCES `Theme` (`theme_id`),
    CONSTRAINT `fk_route_city` FOREIGN KEY (`city_id`) REFERENCES `City` (`city_id`),
    CONSTRAINT `fk_route_creator` FOREIGN KEY (`creator_id`) REFERENCES `User` (`user_id`),
    CONSTRAINT `chk_route_total_distance` CHECK (`total_distance` >= 0),
    CONSTRAINT `chk_route_estimated_duration` CHECK (`estimated_duration` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Route_Detail` (
    `route_id` INT NOT NULL,
    `detail_description` LONGTEXT NULL,
    `cultural_background` TEXT NULL,
    `tips` TEXT NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`route_id`),
    CONSTRAINT `fk_route_detail_route` FOREIGN KEY (`route_id`) REFERENCES `Route` (`route_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `POI` (
    `poi_id` INT NOT NULL AUTO_INCREMENT,
    `poi_name` VARCHAR(100) NOT NULL,
    `category_id` INT NOT NULL,
    `city_id` INT NOT NULL,
    `address` VARCHAR(200) NOT NULL,
    `latitude` DECIMAL(10,8) NOT NULL,
    `longitude` DECIMAL(11,8) NOT NULL,
    `description` TEXT NULL,
    `image_url` VARCHAR(255) NULL,
    PRIMARY KEY (`poi_id`),
    CONSTRAINT `fk_poi_category` FOREIGN KEY (`category_id`) REFERENCES `Category` (`category_id`),
    CONSTRAINT `fk_poi_city` FOREIGN KEY (`city_id`) REFERENCES `City` (`city_id`),
    CONSTRAINT `chk_poi_latitude` CHECK (`latitude` BETWEEN -90 AND 90),
    CONSTRAINT `chk_poi_longitude` CHECK (`longitude` BETWEEN -180 AND 180)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `POI_Detail` (
    `poi_id` INT NOT NULL,
    `cultural_story` LONGTEXT NULL,
    `visit_tips` TEXT NULL,
    `opening_hours` VARCHAR(100) NULL,
    `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`poi_id`),
    CONSTRAINT `fk_poi_detail_poi` FOREIGN KEY (`poi_id`) REFERENCES `POI` (`poi_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Route_POI` (
    `route_poi_id` INT NOT NULL AUTO_INCREMENT,
    `route_id` INT NOT NULL,
    `poi_id` INT NOT NULL,
    `sequence_order` INT NOT NULL,
    `segment_distance` DECIMAL(8,2) NOT NULL DEFAULT 0.00,
    `estimated_time` INT NOT NULL DEFAULT 0,
    `note` TEXT NULL,
    PRIMARY KEY (`route_poi_id`),
    CONSTRAINT `fk_route_poi_route` FOREIGN KEY (`route_id`) REFERENCES `Route` (`route_id`) ON DELETE CASCADE,
    CONSTRAINT `fk_route_poi_poi` FOREIGN KEY (`poi_id`) REFERENCES `POI` (`poi_id`),
    CONSTRAINT `chk_route_poi_sequence_order` CHECK (`sequence_order` > 0),
    CONSTRAINT `chk_route_poi_segment_distance` CHECK (`segment_distance` >= 0),
    CONSTRAINT `chk_route_poi_estimated_time` CHECK (`estimated_time` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Review` (
    `review_id` INT NOT NULL AUTO_INCREMENT,
    `route_id` INT NOT NULL,
    `user_id` INT NOT NULL,
    `rating` DECIMAL(2,1) NOT NULL,
    `comment` TEXT NULL,
    `review_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`review_id`),
    CONSTRAINT `fk_review_route` FOREIGN KEY (`route_id`) REFERENCES `Route` (`route_id`) ON DELETE CASCADE,
    CONSTRAINT `fk_review_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`) ON DELETE CASCADE,
    CONSTRAINT `chk_review_rating` CHECK (`rating` >= 0 AND `rating` <= 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `User_Collection` (
    `collection_id` INT NOT NULL AUTO_INCREMENT,
    `user_id` INT NOT NULL,
    `route_id` INT NOT NULL,
    `collect_time` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`collection_id`),
    CONSTRAINT `fk_collection_user` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`) ON DELETE CASCADE,
    CONSTRAINT `fk_collection_route` FOREIGN KEY (`route_id`) REFERENCES `Route` (`route_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `Route_View_Log` (
    `view_id` BIGINT NOT NULL AUTO_INCREMENT,
    `route_id` INT NOT NULL,
    `user_id` INT NULL,
    `ip_address` VARCHAR(45) NULL,
    `view_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`view_id`, `view_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
PARTITION BY RANGE COLUMNS (`view_time`) (
    PARTITION `p2026` VALUES LESS THAN ('2027-01-01'),
    PARTITION `p2027` VALUES LESS THAN ('2028-01-01'),
    PARTITION `pmax` VALUES LESS THAN (MAXVALUE)
);

CREATE TABLE `Route_Stats_Cache` (
    `route_id` INT NOT NULL,
    `route_name` VARCHAR(100) NOT NULL,
    `view_count` INT NOT NULL DEFAULT 0,
    `collect_count` INT NOT NULL DEFAULT 0,
    `review_count` INT NOT NULL DEFAULT 0,
    `avg_rating` DECIMAL(4,2) NOT NULL DEFAULT 0.00,
    `min_rating` DECIMAL(4,2) NOT NULL DEFAULT 0.00,
    `max_rating` DECIMAL(4,2) NOT NULL DEFAULT 0.00,
    `popularity_score` DECIMAL(12,2) NOT NULL DEFAULT 0.00,
    `refreshed_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`route_id`),
    CONSTRAINT `fk_route_stats_cache_route`
        FOREIGN KEY (`route_id`) REFERENCES `Route` (`route_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

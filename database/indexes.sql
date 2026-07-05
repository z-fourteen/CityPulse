-- CITYWALK indexes and additional constraints.
-- Run after database/schema.sql.

ALTER TABLE `User`
    ADD CONSTRAINT `uk_user_username` UNIQUE (`username`),
    ADD CONSTRAINT `uk_user_phone_number` UNIQUE (`phone_number`);

ALTER TABLE `Theme`
    ADD CONSTRAINT `uk_theme_name` UNIQUE (`theme_name`);

ALTER TABLE `Category`
    ADD CONSTRAINT `uk_category_name` UNIQUE (`category_name`);

ALTER TABLE `City`
    ADD CONSTRAINT `uk_city_name` UNIQUE (`city_name`);

CREATE INDEX `idx_city_initial_name` ON `City` (`pinyin_initial`, `city_name`);

ALTER TABLE `POI`
    ADD CONSTRAINT `uk_poi_coordinate` UNIQUE (`latitude`, `longitude`);

ALTER TABLE `Route_POI`
    ADD CONSTRAINT `uk_route_poi_sequence` UNIQUE (`route_id`, `sequence_order`);

ALTER TABLE `Review`
    ADD CONSTRAINT `uk_review_user_route` UNIQUE (`user_id`, `route_id`);

ALTER TABLE `User_Collection`
    ADD CONSTRAINT `uk_collection_user_route` UNIQUE (`user_id`, `route_id`);

CREATE INDEX `idx_route_city_status` ON `Route` (`city_id`, `status`);
CREATE INDEX `idx_route_theme_status` ON `Route` (`theme_id`, `status`);
CREATE INDEX `idx_route_creator_status` ON `Route` (`creator_id`, `status`);
CREATE INDEX `idx_route_create_time` ON `Route` (`create_time`);
CREATE INDEX `idx_route_update_time` ON `Route` (`update_time`);
CREATE INDEX `idx_route_status_update` ON `Route` (`status`, `update_time`, `route_id`);
CREATE INDEX `idx_route_status_city_update` ON `Route` (`status`, `city_id`, `update_time`, `route_id`);
CREATE INDEX `idx_route_status_theme_update` ON `Route` (`status`, `theme_id`, `update_time`, `route_id`);

CREATE INDEX `idx_poi_city_category` ON `POI` (`city_id`, `category_id`);
CREATE INDEX `idx_poi_category` ON `POI` (`category_id`);
CREATE INDEX `idx_poi_name` ON `POI` (`poi_name`);
CREATE INDEX `idx_poi_name_city` ON `POI` (`poi_name`, `city_id`);

CREATE INDEX `idx_route_poi_route_order` ON `Route_POI` (`route_id`, `sequence_order`);
CREATE INDEX `idx_route_poi_poi` ON `Route_POI` (`poi_id`);
CREATE INDEX `idx_route_poi_poi_route` ON `Route_POI` (`poi_id`, `route_id`);

CREATE INDEX `idx_review_route_time` ON `Review` (`route_id`, `review_time`);
CREATE INDEX `idx_review_user_time` ON `Review` (`user_id`, `review_time`);

CREATE INDEX `idx_collection_route_time` ON `User_Collection` (`route_id`, `collect_time`);
CREATE INDEX `idx_collection_user_time` ON `User_Collection` (`user_id`, `collect_time`);

CREATE INDEX `idx_view_log_route_time` ON `Route_View_Log` (`route_id`, `view_time`, `view_id`);
CREATE INDEX `idx_view_log_user_time` ON `Route_View_Log` (`user_id`, `view_time`, `view_id`);

CREATE INDEX `idx_route_stats_cache_popularity`
    ON `Route_Stats_Cache` (`popularity_score`, `route_id`);
CREATE INDEX `idx_route_stats_cache_rating`
    ON `Route_Stats_Cache` (`avg_rating`, `route_id`);

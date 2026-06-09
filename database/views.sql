-- CITYWALK statistic views.
-- Run after database/schema.sql and database/indexes.sql.

DROP VIEW IF EXISTS `Route_Stats`;
DROP VIEW IF EXISTS `POI_Stats`;

CREATE VIEW `Route_Stats` AS
SELECT
    r.`route_id`,
    r.`route_name`,
    COUNT(DISTINCT rvl.`view_id`) AS `view_count`,
    COUNT(DISTINCT uc.`collection_id`) AS `collect_count`,
    COUNT(DISTINCT rev.`review_id`) AS `review_count`,
    COALESCE(ROUND(AVG(rev.`rating`), 2), 0) AS `avg_rating`,
    COALESCE(MIN(rev.`rating`), 0) AS `min_rating`,
    COALESCE(MAX(rev.`rating`), 0) AS `max_rating`,
    ROUND(
        COUNT(DISTINCT rvl.`view_id`) * 0.3
        + COUNT(DISTINCT uc.`collection_id`) * 0.5
        + COALESCE(AVG(rev.`rating`), 0) * 100 * 0.2,
        2
    ) AS `popularity_score`
FROM `Route` r
LEFT JOIN `Route_View_Log` rvl ON r.`route_id` = rvl.`route_id`
LEFT JOIN `User_Collection` uc ON r.`route_id` = uc.`route_id`
LEFT JOIN `Review` rev ON r.`route_id` = rev.`route_id`
GROUP BY r.`route_id`, r.`route_name`;

CREATE VIEW `POI_Stats` AS
SELECT
    p.`poi_id`,
    p.`poi_name`,
    COUNT(DISTINCT rp.`route_id`) AS `route_count`,
    COUNT(DISTINCT CASE WHEN r.`status` = 'published' THEN rp.`route_id` END) AS `published_route_count`,
    COUNT(DISTINCT rp.`route_id`) AS `visit_count`
FROM `POI` p
LEFT JOIN `Route_POI` rp ON p.`poi_id` = rp.`poi_id`
LEFT JOIN `Route` r ON rp.`route_id` = r.`route_id`
GROUP BY p.`poi_id`, p.`poi_name`;

-- CITYWALK typical queries.
-- Use ? as application-side parameters.

-- 1. Published route list with dimension and statistic information.
SELECT
    r.`route_id`,
    r.`route_name`,
    t.`theme_name`,
    c.`city_name`,
    r.`description`,
    r.`cover_image_url`,
    r.`total_distance`,
    r.`estimated_duration`,
    rs.`view_count`,
    rs.`collect_count`,
    rs.`review_count`,
    rs.`avg_rating`,
    rs.`popularity_score`
FROM `Route` r
JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
JOIN `City` c ON r.`city_id` = c.`city_id`
JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
WHERE r.`status` = 'published'
ORDER BY rs.`popularity_score` DESC, r.`create_time` DESC;

-- 2. Filter published routes by city and theme.
SELECT
    r.`route_id`,
    r.`route_name`,
    t.`theme_name`,
    c.`city_name`,
    rs.`avg_rating`,
    rs.`popularity_score`
FROM `Route` r
JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
JOIN `City` c ON r.`city_id` = c.`city_id`
JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
WHERE r.`status` = 'published'
  AND (? IS NULL OR r.`city_id` = ?)
  AND (? IS NULL OR r.`theme_id` = ?)
ORDER BY rs.`popularity_score` DESC;

-- 3. Route detail base information.
SELECT
    r.`route_id`,
    r.`route_name`,
    t.`theme_name`,
    c.`city_name`,
    u.`username` AS `creator_name`,
    r.`description`,
    r.`cover_image_url`,
    r.`total_distance`,
    r.`estimated_duration`,
    rs.`view_count`,
    rs.`collect_count`,
    rs.`review_count`,
    rs.`avg_rating`
FROM `Route` r
JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
JOIN `City` c ON r.`city_id` = c.`city_id`
JOIN `User` u ON r.`creator_id` = u.`user_id`
JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
WHERE r.`route_id` = ?
  AND r.`status` = 'published';

-- 4. Route long-text detail.
SELECT
    r.`route_id`,
    r.`route_name`,
    rd.`detail_description`,
    rd.`cultural_background`,
    rd.`tips`
FROM `Route` r
LEFT JOIN `Route_Detail` rd ON r.`route_id` = rd.`route_id`
WHERE r.`route_id` = ?
  AND r.`status` = 'published';

-- 5. Ordered POI sequence for route map display.
SELECT
    rp.`sequence_order`,
    p.`poi_id`,
    p.`poi_name`,
    cat.`category_name`,
    p.`address`,
    p.`latitude`,
    p.`longitude`,
    p.`description`,
    p.`image_url`,
    rp.`segment_distance`,
    rp.`estimated_time`,
    rp.`note`
FROM `Route_POI` rp
JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
JOIN `Category` cat ON p.`category_id` = cat.`category_id`
WHERE rp.`route_id` = ?
ORDER BY rp.`sequence_order` ASC;

-- 6. POI long-text detail.
SELECT
    p.`poi_id`,
    p.`poi_name`,
    p.`description`,
    p.`image_url`,
    pd.`cultural_story`,
    pd.`visit_tips`,
    pd.`opening_hours`
FROM `POI` p
LEFT JOIN `POI_Detail` pd ON p.`poi_id` = pd.`poi_id`
WHERE p.`poi_id` = ?;

-- 7. Route reviews.
SELECT
    rev.`review_id`,
    rev.`rating`,
    rev.`comment`,
    rev.`review_time`,
    u.`username`
FROM `Review` rev
JOIN `User` u ON rev.`user_id` = u.`user_id`
WHERE rev.`route_id` = ?
ORDER BY rev.`review_time` DESC;

-- 8. Add a route view record.
INSERT INTO `Route_View_Log` (`route_id`, `user_id`, `ip_address`)
VALUES (?, ?, ?);

-- 9. Add or update a route review.
INSERT INTO `Review` (`route_id`, `user_id`, `rating`, `comment`)
VALUES (?, ?, ?, ?)
ON DUPLICATE KEY UPDATE
    `rating` = VALUES(`rating`),
    `comment` = VALUES(`comment`),
    `review_time` = CURRENT_TIMESTAMP;

-- 10. Add route collection.
INSERT INTO `User_Collection` (`user_id`, `route_id`)
VALUES (?, ?);

-- 11. Cancel route collection.
DELETE FROM `User_Collection`
WHERE `user_id` = ?
  AND `route_id` = ?;

-- 12. User collection list.
SELECT
    r.`route_id`,
    r.`route_name`,
    t.`theme_name`,
    c.`city_name`,
    uc.`collect_time`,
    rs.`avg_rating`,
    rs.`popularity_score`
FROM `User_Collection` uc
JOIN `Route` r ON uc.`route_id` = r.`route_id`
JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
JOIN `City` c ON r.`city_id` = c.`city_id`
JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
WHERE uc.`user_id` = ?
  AND r.`status` = 'published'
ORDER BY uc.`collect_time` DESC;

-- 13. POI search by city, category, and keyword.
SELECT
    p.`poi_id`,
    p.`poi_name`,
    cat.`category_name`,
    c.`city_name`,
    p.`address`,
    p.`latitude`,
    p.`longitude`,
    p.`image_url`,
    ps.`route_count`
FROM `POI` p
JOIN `Category` cat ON p.`category_id` = cat.`category_id`
JOIN `City` c ON p.`city_id` = c.`city_id`
JOIN `POI_Stats` ps ON p.`poi_id` = ps.`poi_id`
WHERE (? IS NULL OR p.`city_id` = ?)
  AND (? IS NULL OR p.`category_id` = ?)
  AND (? IS NULL OR p.`poi_name` LIKE CONCAT('%', ?, '%'))
ORDER BY ps.`route_count` DESC, p.`poi_name` ASC;

-- 14. POI search by category only.
SELECT
    p.`poi_id`,
    p.`poi_name`,
    cat.`category_name`,
    c.`city_name`,
    p.`address`,
    p.`image_url`
FROM `POI` p
JOIN `Category` cat ON p.`category_id` = cat.`category_id`
JOIN `City` c ON p.`city_id` = c.`city_id`
WHERE p.`category_id` = ?
ORDER BY p.`poi_name` ASC;

-- 15. Routes containing a specific POI.
SELECT
    r.`route_id`,
    r.`route_name`,
    t.`theme_name`,
    c.`city_name`,
    rp.`sequence_order`,
    rp.`segment_distance`
FROM `Route_POI` rp
JOIN `Route` r ON rp.`route_id` = r.`route_id`
JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
JOIN `City` c ON r.`city_id` = c.`city_id`
WHERE rp.`poi_id` = ?
  AND r.`status` = 'published'
ORDER BY r.`route_id`, rp.`sequence_order`;

-- 16. POI category distribution in a city.
SELECT
    cat.`category_name`,
    COUNT(p.`poi_id`) AS `poi_count`
FROM `Category` cat
LEFT JOIN `POI` p ON cat.`category_id` = p.`category_id`
    AND p.`city_id` = ?
GROUP BY cat.`category_id`, cat.`category_name`
ORDER BY `poi_count` DESC, cat.`category_name` ASC;

-- 17. Route view trend by month.
-- Route_View_Log is partitioned by view_time, so this query can prune partitions
-- when the date range is provided.
SELECT
    DATE_FORMAT(`view_time`, '%Y-%m') AS `view_month`,
    COUNT(*) AS `view_count`
FROM `Route_View_Log`
WHERE `route_id` = ?
  AND `view_time` >= ?
  AND `view_time` < ?
GROUP BY DATE_FORMAT(`view_time`, '%Y-%m')
ORDER BY `view_month` ASC;

-- 18. Editor route management list.
SELECT
    r.`route_id`,
    r.`route_name`,
    t.`theme_name`,
    c.`city_name`,
    r.`status`,
    r.`create_time`,
    r.`update_time`
FROM `Route` r
JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
JOIN `City` c ON r.`city_id` = c.`city_id`
WHERE r.`creator_id` = ?
ORDER BY r.`update_time` DESC;

-- 19. Admin route audit list.
SELECT
    r.`route_id`,
    r.`route_name`,
    u.`username` AS `creator_name`,
    t.`theme_name`,
    c.`city_name`,
    r.`create_time`
FROM `Route` r
JOIN `User` u ON r.`creator_id` = u.`user_id`
JOIN `Theme` t ON r.`theme_id` = t.`theme_id`
JOIN `City` c ON r.`city_id` = c.`city_id`
WHERE r.`status` = 'pending'
ORDER BY r.`create_time` ASC;

-- 20. Admin audit operation.
UPDATE `Route`
SET `status` = ?
WHERE `route_id` = ?
  AND `status` = 'pending';

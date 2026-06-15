-- MySQL dump 10.13  Distrib 8.0.45, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: CityPulse
-- ------------------------------------------------------
-- Server version	8.0.45

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `CityPulse`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `CityPulse` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `CityPulse`;

--
-- Table structure for table `category`
--

DROP TABLE IF EXISTS `category`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `category` (
  `category_id` int NOT NULL AUTO_INCREMENT,
  `category_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `category_description` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `icon_path` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`category_id`),
  UNIQUE KEY `uk_category_name` (`category_name`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `category`
--

LOCK TABLES `category` WRITE;
/*!40000 ALTER TABLE `category` DISABLE KEYS */;
INSERT INTO `category` VALUES (1,'博物馆','展示历史、文化、艺术或科技主题的公共场馆','/icons/museum.svg','2026-06-15 15:04:53'),(2,'古建筑','具有历史价值的建筑或建筑群','/icons/building.svg','2026-06-15 15:04:53'),(3,'街区','适合步行探索的特色城市街区','/icons/street.svg','2026-06-15 15:04:53'),(4,'餐厅','代表地方饮食文化的餐饮地点','/icons/restaurant.svg','2026-06-15 15:04:53'),(5,'公园','城市绿地、湖区或生态空间','/icons/park.svg','2026-06-15 15:04:53'),(6,'纪念地','具有纪念意义的历史地点','/icons/monument.svg','2026-06-15 15:04:53');
/*!40000 ALTER TABLE `category` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `city`
--

DROP TABLE IF EXISTS `city`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `city` (
  `city_id` int NOT NULL AUTO_INCREMENT,
  `city_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `province` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `region` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `latitude` decimal(10,8) NOT NULL,
  `longitude` decimal(11,8) NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`city_id`),
  UNIQUE KEY `uk_city_name` (`city_name`),
  CONSTRAINT `chk_city_latitude` CHECK ((`latitude` between -(90) and 90)),
  CONSTRAINT `chk_city_longitude` CHECK ((`longitude` between -(180) and 180))
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `city`
--

LOCK TABLES `city` WRITE;
/*!40000 ALTER TABLE `city` DISABLE KEYS */;
INSERT INTO `city` VALUES (1,'北京','北京市','CN-BJ',39.90420000,116.40740000,'兼具历史纵深与现代活力的首都城市','2026-06-15 15:04:53'),(2,'上海','上海市','CN-SH',31.23040000,121.47370000,'开放、多元、具有海派文化特色的城市','2026-06-15 15:04:53'),(3,'杭州','浙江省','CN-ZJ-HZ',30.27410000,120.15510000,'以西湖、人文遗迹和数字产业闻名的江南城市','2026-06-15 15:04:53');
/*!40000 ALTER TABLE `city` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `poi`
--

DROP TABLE IF EXISTS `poi`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `poi` (
  `poi_id` int NOT NULL AUTO_INCREMENT,
  `poi_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `category_id` int NOT NULL,
  `city_id` int NOT NULL,
  `address` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `latitude` decimal(10,8) NOT NULL,
  `longitude` decimal(11,8) NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `image_url` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`poi_id`),
  UNIQUE KEY `uk_poi_coordinate` (`latitude`,`longitude`),
  KEY `idx_poi_city_category` (`city_id`,`category_id`),
  KEY `idx_poi_category` (`category_id`),
  KEY `idx_poi_name` (`poi_name`),
  CONSTRAINT `fk_poi_category` FOREIGN KEY (`category_id`) REFERENCES `category` (`category_id`),
  CONSTRAINT `fk_poi_city` FOREIGN KEY (`city_id`) REFERENCES `city` (`city_id`),
  CONSTRAINT `chk_poi_latitude` CHECK ((`latitude` between -(90) and 90)),
  CONSTRAINT `chk_poi_longitude` CHECK ((`longitude` between -(180) and 180))
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `poi`
--

LOCK TABLES `poi` WRITE;
/*!40000 ALTER TABLE `poi` DISABLE KEYS */;
INSERT INTO `poi` VALUES (1,'故宫博物院',1,1,'北京市东城区景山前街4号',39.91634500,116.39715500,'明清两代皇家宫殿，中国古代宫廷建筑与文物收藏的重要代表。','/image/pois/gugong.jpg'),(2,'景山公园',5,1,'北京市西城区景山西街44号',39.92505200,116.39673300,'位于北京中轴线上的历史公园，可俯瞰故宫和老城格局。','/image/pois/jingshan.jpg'),(3,'南锣鼓巷',3,1,'北京市东城区南锣鼓巷',39.93709000,116.40397000,'北京代表性胡同街区，融合传统肌理与当代消费空间。','/image/pois/nanluoguxiang.jpg'),(4,'中共一大会址纪念馆',6,2,'上海市黄浦区黄陂南路374号',31.22210200,121.47548700,'中国共产党第一次全国代表大会会址，红色文化重要纪念地。','/image/pois/cpc-first-congress.jpg'),(5,'武康大楼',2,2,'上海市徐汇区淮海中路1850号',31.20575000,121.43714000,'上海历史建筑代表之一，体现海派城市风貌。','/image/pois/wukang-building.jpg'),(6,'田子坊',3,2,'上海市黄浦区泰康路210弄',31.21047700,121.46933700,'由里弄空间发展出的文艺创意街区。','/image/pois/tianzifang.jpg'),(7,'西湖断桥',5,3,'杭州市西湖区北山街',30.25903000,120.14923000,'西湖经典景点之一，承载白蛇传等民间文化记忆。','/image/pois/duanqiao.jpg'),(8,'中国茶叶博物馆',1,3,'杭州市西湖区龙井路88号',30.23687000,120.12066000,'展示中国茶文化和茶产业历史的专题博物馆。','/image/pois/tea-museum.jpg'),(9,'河坊街',3,3,'杭州市上城区河坊街',30.24690000,120.17455000,'杭州传统商业街区，集中体现地方小吃与市井文化。','/image/pois/hefang-street.jpg');
/*!40000 ALTER TABLE `poi` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `poi_detail`
--

DROP TABLE IF EXISTS `poi_detail`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `poi_detail` (
  `poi_id` int NOT NULL,
  `cultural_story` longtext COLLATE utf8mb4_unicode_ci,
  `visit_tips` text COLLATE utf8mb4_unicode_ci,
  `opening_hours` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`poi_id`),
  CONSTRAINT `fk_poi_detail_poi` FOREIGN KEY (`poi_id`) REFERENCES `poi` (`poi_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `poi_detail`
--

LOCK TABLES `poi_detail` WRITE;
/*!40000 ALTER TABLE `poi_detail` DISABLE KEYS */;
INSERT INTO `poi_detail` VALUES (1,'故宫博物院承载明清宫廷空间秩序，是理解北京中轴线和古代礼制建筑的重要入口。','建议提前预约，从午门进入并预留充足参观时间。','08:30-17:00','2026-06-15 15:04:53','2026-06-15 15:04:53'),(2,'景山由皇家园林演变为公共公园，登上万春亭可观察北京老城空间层次。','适合作为故宫之后的登高观察点。','06:00-21:00','2026-06-15 15:04:53','2026-06-15 15:04:53'),(3,'南锣鼓巷所在区域保留胡同肌理，也呈现传统社区与当代商业的混合形态。','避开高峰时段，适合慢行观察胡同支巷。','全天开放','2026-06-15 15:04:53','2026-06-15 15:04:53'),(4,'中共一大会址是上海红色文化叙事的核心地点之一。','建议结合周边新天地街区一起参观。','09:00-17:00','2026-06-15 15:04:53','2026-06-15 15:04:53'),(5,'武康大楼体现上海近现代城市建筑风貌，是海派文化的重要视觉符号。','适合在街角观察建筑立面与街道尺度。','外观全天可见','2026-06-15 15:04:53','2026-06-15 15:04:53'),(6,'田子坊由里弄空间发展为创意消费街区，体现城市更新中的空间再利用。','巷道较窄，建议步行游览。','10:00-22:00','2026-06-15 15:04:53','2026-06-15 15:04:53'),(7,'断桥是西湖文化景观中的经典地点，也承载白蛇传等民间叙事。','清晨或傍晚游览体验更好。','全天开放','2026-06-15 15:04:53','2026-06-15 15:04:53'),(8,'中国茶叶博物馆展示茶文化历史、工艺和生活方式。','可与龙井周边步行路线结合。','09:00-17:00','2026-06-15 15:04:53','2026-06-15 15:04:53'),(9,'河坊街集中展现杭州传统商业、市井饮食和地方手工艺。','适合路线末尾补充餐饮体验。','全天开放','2026-06-15 15:04:53','2026-06-15 15:04:53');
/*!40000 ALTER TABLE `poi_detail` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Temporary view structure for view `poi_stats`
--

DROP TABLE IF EXISTS `poi_stats`;
/*!50001 DROP VIEW IF EXISTS `poi_stats`*/;
SET @saved_cs_client     = @@character_set_client;
/*!50503 SET character_set_client = utf8mb4 */;
/*!50001 CREATE VIEW `poi_stats` AS SELECT 
 1 AS `poi_id`,
 1 AS `poi_name`,
 1 AS `route_count`,
 1 AS `published_route_count`,
 1 AS `visit_count`*/;
SET character_set_client = @saved_cs_client;

--
-- Table structure for table `review`
--

DROP TABLE IF EXISTS `review`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `review` (
  `review_id` int NOT NULL AUTO_INCREMENT,
  `route_id` int NOT NULL,
  `user_id` int NOT NULL,
  `rating` decimal(2,1) NOT NULL,
  `comment` text COLLATE utf8mb4_unicode_ci,
  `review_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`review_id`),
  UNIQUE KEY `uk_review_user_route` (`user_id`,`route_id`),
  KEY `idx_review_route_time` (`route_id`,`review_time`),
  KEY `idx_review_user_time` (`user_id`,`review_time`),
  CONSTRAINT `fk_review_route` FOREIGN KEY (`route_id`) REFERENCES `route` (`route_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_review_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`user_id`) ON DELETE CASCADE,
  CONSTRAINT `chk_review_rating` CHECK (((`rating` >= 0) and (`rating` <= 5)))
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `review`
--

LOCK TABLES `review` WRITE;
/*!40000 ALTER TABLE `review` DISABLE KEYS */;
INSERT INTO `review` VALUES (1,1,1,4.8,'路线顺序很清楚，景山视角特别适合理解北京中轴线。','2026-06-01 03:20:00'),(2,1,4,4.5,'步行距离适中，胡同部分很有生活感。','2026-06-02 08:05:00'),(3,2,1,4.6,'红色文化和建筑观察结合得很好。','2026-06-03 11:30:00'),(4,3,4,4.2,'路线比较长，但茶文化部分很有特色。','2026-06-04 05:45:00');
/*!40000 ALTER TABLE `review` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `route`
--

DROP TABLE IF EXISTS `route`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `route` (
  `route_id` int NOT NULL AUTO_INCREMENT,
  `route_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `theme_id` int NOT NULL,
  `city_id` int NOT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `cover_image_url` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `creator_id` int NOT NULL,
  `status` enum('draft','pending','published','archived') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'draft',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `total_distance` decimal(8,2) NOT NULL DEFAULT '0.00',
  `estimated_duration` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`route_id`),
  KEY `idx_route_city_status` (`city_id`,`status`),
  KEY `idx_route_theme_status` (`theme_id`,`status`),
  KEY `idx_route_creator_status` (`creator_id`,`status`),
  KEY `idx_route_create_time` (`create_time`),
  CONSTRAINT `fk_route_city` FOREIGN KEY (`city_id`) REFERENCES `city` (`city_id`),
  CONSTRAINT `fk_route_creator` FOREIGN KEY (`creator_id`) REFERENCES `user` (`user_id`),
  CONSTRAINT `fk_route_theme` FOREIGN KEY (`theme_id`) REFERENCES `theme` (`theme_id`),
  CONSTRAINT `chk_route_estimated_duration` CHECK ((`estimated_duration` >= 0)),
  CONSTRAINT `chk_route_total_distance` CHECK ((`total_distance` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `route`
--

LOCK TABLES `route` WRITE;
/*!40000 ALTER TABLE `route` DISABLE KEYS */;
INSERT INTO `route` VALUES (1,'北京中轴文化漫步',2,1,'从故宫到景山再到胡同街区，体验北京老城空间秩序与生活气息。','/image/routes/beijing-axis.jpg',2,'published','2026-06-15 15:04:53','2026-06-15 15:04:53',3.60,150),(2,'上海红色与海派建筑线',1,2,'串联红色纪念地与历史建筑，理解上海的近现代城市记忆。','/image/routes/shanghai-red-architecture.jpg',2,'published','2026-06-15 15:04:53','2026-06-15 15:04:53',4.20,180),(3,'杭州西湖茶文化路线',4,3,'从西湖景观到茶文化展馆，再延伸到传统街区。','/image/routes/hangzhou-tea.jpg',2,'published','2026-06-15 15:04:53','2026-06-15 15:04:53',8.50,240),(4,'北京胡同美食预备线',3,1,'围绕胡同与餐饮文化设计的路线草稿。','/image/routes/beijing-hutong-food.jpg',2,'draft','2026-06-15 15:04:53','2026-06-15 15:04:53',2.10,90),(5,'北京中轴环线体验',2,1,'从故宫出发，经景山观察老城格局后回到故宫，体现环线设计。','/image/routes/beijing-axis-loop.jpg',2,'published','2026-06-15 15:04:53','2026-06-15 15:04:53',2.30,110);
/*!40000 ALTER TABLE `route` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `route_detail`
--

DROP TABLE IF EXISTS `route_detail`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `route_detail` (
  `route_id` int NOT NULL,
  `detail_description` longtext COLLATE utf8mb4_unicode_ci,
  `cultural_background` text COLLATE utf8mb4_unicode_ci,
  `tips` text COLLATE utf8mb4_unicode_ci,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`route_id`),
  CONSTRAINT `fk_route_detail_route` FOREIGN KEY (`route_id`) REFERENCES `route` (`route_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `route_detail`
--

LOCK TABLES `route_detail` WRITE;
/*!40000 ALTER TABLE `route_detail` DISABLE KEYS */;
INSERT INTO `route_detail` VALUES (1,'本路线以北京中轴线为观察对象，先进入故宫理解宫城空间，再登景山回望老城，最后进入胡同街区感受日常生活。','北京中轴线体现传统都城规划秩序，也是理解城市历史空间的重要线索。','建议上午从故宫开始，下午进入胡同街区。','2026-06-15 15:04:53','2026-06-15 15:04:53'),(2,'路线从中共一大会址出发，延伸至武康大楼和田子坊，结合红色文化、历史建筑与创意街区。','上海近现代城市记忆具有多层叠加特征，红色叙事与海派建筑都是重要组成部分。','建议穿舒适鞋，部分路段适合拍照但注意交通安全。','2026-06-15 15:04:53','2026-06-15 15:04:53'),(3,'路线从西湖断桥开始，转向茶叶博物馆理解茶文化，最后在河坊街体验传统商业与饮食。','杭州的城市文化与西湖景观、茶文化、市井街区联系紧密。','路线较长，可拆分为半日或一日行程。','2026-06-15 15:04:53','2026-06-15 15:04:53'),(4,'草稿路线，计划围绕胡同和餐饮文化继续补充 POI。','胡同饮食是北京日常生活文化的一部分。','待补充。','2026-06-15 15:04:53','2026-06-15 15:04:53'),(5,'环线路线从故宫出发，经景山后回到故宫，重点展示同一 POI 在路线起点和终点重复出现的合法性。','环线设计适合表达闭合游览轨迹，数据库通过 sequence_order 区分同一 POI 的不同位置。','适合用于测试 Route_POI 的重复 POI 场景。','2026-06-15 15:04:53','2026-06-15 15:04:53');
/*!40000 ALTER TABLE `route_detail` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `route_poi`
--

DROP TABLE IF EXISTS `route_poi`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `route_poi` (
  `route_poi_id` int NOT NULL AUTO_INCREMENT,
  `route_id` int NOT NULL,
  `poi_id` int NOT NULL,
  `sequence_order` int NOT NULL,
  `segment_distance` decimal(8,2) NOT NULL DEFAULT '0.00',
  `estimated_time` int NOT NULL DEFAULT '0',
  `note` text COLLATE utf8mb4_unicode_ci,
  PRIMARY KEY (`route_poi_id`),
  UNIQUE KEY `uk_route_poi_sequence` (`route_id`,`sequence_order`),
  KEY `idx_route_poi_route_order` (`route_id`,`sequence_order`),
  KEY `idx_route_poi_poi` (`poi_id`),
  CONSTRAINT `fk_route_poi_poi` FOREIGN KEY (`poi_id`) REFERENCES `poi` (`poi_id`),
  CONSTRAINT `fk_route_poi_route` FOREIGN KEY (`route_id`) REFERENCES `route` (`route_id`) ON DELETE CASCADE,
  CONSTRAINT `chk_route_poi_estimated_time` CHECK ((`estimated_time` >= 0)),
  CONSTRAINT `chk_route_poi_segment_distance` CHECK ((`segment_distance` >= 0)),
  CONSTRAINT `chk_route_poi_sequence_order` CHECK ((`sequence_order` > 0))
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `route_poi`
--

LOCK TABLES `route_poi` WRITE;
/*!40000 ALTER TABLE `route_poi` DISABLE KEYS */;
INSERT INTO `route_poi` VALUES (1,1,1,1,0.00,0,'路线起点，重点观察宫殿建筑轴线。'),(2,1,2,2,1.10,25,'登高回看故宫与城市中轴线。'),(3,1,3,3,2.50,55,'进入胡同街区，感受老城生活空间。'),(4,2,4,1,0.00,0,'从红色文化纪念地开始。'),(5,2,5,2,3.10,70,'观察海派历史建筑形态。'),(6,2,6,3,1.10,30,'以创意街区收束路线。'),(7,3,7,1,0.00,0,'从西湖经典景观进入主题。'),(8,3,8,2,5.40,110,'了解茶文化的历史脉络。'),(9,3,9,3,3.10,65,'在传统商业街区体验地方饮食文化。'),(10,4,3,1,0.00,0,'草稿路线起点。'),(11,5,1,1,0.00,0,'环线起点：从故宫出发。'),(12,5,2,2,1.10,25,'登景山观察北京中轴线。'),(13,5,1,3,1.20,30,'环线终点：回到故宫。');
/*!40000 ALTER TABLE `route_poi` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Temporary view structure for view `route_stats`
--

DROP TABLE IF EXISTS `route_stats`;
/*!50001 DROP VIEW IF EXISTS `route_stats`*/;
SET @saved_cs_client     = @@character_set_client;
/*!50503 SET character_set_client = utf8mb4 */;
/*!50001 CREATE VIEW `route_stats` AS SELECT 
 1 AS `route_id`,
 1 AS `route_name`,
 1 AS `view_count`,
 1 AS `collect_count`,
 1 AS `review_count`,
 1 AS `avg_rating`,
 1 AS `min_rating`,
 1 AS `max_rating`,
 1 AS `popularity_score`*/;
SET character_set_client = @saved_cs_client;

--
-- Table structure for table `route_view_log`
--

DROP TABLE IF EXISTS `route_view_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `route_view_log` (
  `view_id` bigint NOT NULL AUTO_INCREMENT,
  `route_id` int NOT NULL,
  `user_id` int DEFAULT NULL,
  `ip_address` varchar(45) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `view_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`view_id`,`view_time`),
  KEY `idx_view_log_route_time` (`route_id`,`view_time`,`view_id`),
  KEY `idx_view_log_user_time` (`user_id`,`view_time`,`view_id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
/*!50500 PARTITION BY RANGE  COLUMNS(view_time)
(PARTITION p2026 VALUES LESS THAN ('2027-01-01') ENGINE = InnoDB,
 PARTITION p2027 VALUES LESS THAN ('2028-01-01') ENGINE = InnoDB,
 PARTITION pmax VALUES LESS THAN (MAXVALUE) ENGINE = InnoDB) */;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `route_view_log`
--

LOCK TABLES `route_view_log` WRITE;
/*!40000 ALTER TABLE `route_view_log` DISABLE KEYS */;
INSERT INTO `route_view_log` VALUES (1,1,1,'192.168.1.10','2026-06-01 10:00:00'),(2,1,1,'192.168.1.10','2026-06-01 11:00:00'),(3,1,4,'192.168.1.11','2026-06-02 15:40:00'),(4,1,NULL,'203.0.113.21','2026-06-02 18:10:00'),(5,2,1,'192.168.1.10','2026-06-03 18:45:00'),(6,2,NULL,'203.0.113.22','2026-06-03 20:00:00'),(7,3,4,'192.168.1.11','2026-06-04 13:00:00'),(8,3,NULL,'203.0.113.23','2026-06-05 09:30:00'),(9,3,1,'192.168.1.10','2026-06-05 10:20:00'),(10,5,1,'192.168.1.10','2026-06-06 10:00:00'),(11,5,NULL,'203.0.113.24','2026-06-06 11:15:00');
/*!40000 ALTER TABLE `route_view_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `theme`
--

DROP TABLE IF EXISTS `theme`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `theme` (
  `theme_id` int NOT NULL AUTO_INCREMENT,
  `theme_name` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `theme_description` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`theme_id`),
  UNIQUE KEY `uk_theme_name` (`theme_name`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `theme`
--

LOCK TABLES `theme` WRITE;
/*!40000 ALTER TABLE `theme` DISABLE KEYS */;
INSERT INTO `theme` VALUES (1,'红色文化','围绕革命历史、纪念地和城市记忆设计的路线','2026-06-15 15:04:53'),(2,'建筑探索','关注历史建筑、城市街区和空间美学','2026-06-15 15:04:53'),(3,'美食文化','串联地方餐饮、老字号与城市烟火气','2026-06-15 15:04:53'),(4,'文艺创意','覆盖展馆、书店、艺术园区与创意街区','2026-06-15 15:04:53'),(5,'自然生态','适合公园、湖区和慢行探索','2026-06-15 15:04:53');
/*!40000 ALTER TABLE `theme` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user`
--

DROP TABLE IF EXISTS `user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user` (
  `user_id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `phone_number` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `role` enum('user','editor','admin') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'user',
  `register_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `last_login` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uk_user_username` (`username`),
  UNIQUE KEY `uk_user_phone_number` (`phone_number`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user`
--

LOCK TABLES `user` WRITE;
/*!40000 ALTER TABLE `user` DISABLE KEYS */;
INSERT INTO `user` VALUES (1,'alice','$2b$placeholder_user','13800000001','user','2026-06-15 15:04:53','2026-06-01 01:00:00'),(2,'bob_editor','$2b$placeholder_editor','13800000002','editor','2026-06-15 15:04:53','2026-06-02 02:30:00'),(3,'admin','$2b$placeholder_admin','13800000003','admin','2026-06-15 15:04:53','2026-06-03 06:20:00'),(4,'chen_user','$2b$placeholder_user2','13800000004','user','2026-06-15 15:04:53','2026-06-04 10:10:00'),(5,'xunzhao','pbkdf2_sha256$120000$68aca9ef82ff717ea2171a04a3e51ba5$d485cb74773a58c1b6c18c0776171834da43493a3627e812ed0a103c83710e2b','123456','user','2026-06-15 15:28:33',NULL);
/*!40000 ALTER TABLE `user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user_collection`
--

DROP TABLE IF EXISTS `user_collection`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_collection` (
  `collection_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `route_id` int NOT NULL,
  `collect_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`collection_id`),
  UNIQUE KEY `uk_collection_user_route` (`user_id`,`route_id`),
  KEY `idx_collection_route_time` (`route_id`,`collect_time`),
  KEY `idx_collection_user_time` (`user_id`,`collect_time`),
  CONSTRAINT `fk_collection_route` FOREIGN KEY (`route_id`) REFERENCES `route` (`route_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_collection_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`user_id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user_collection`
--

LOCK TABLES `user_collection` WRITE;
/*!40000 ALTER TABLE `user_collection` DISABLE KEYS */;
INSERT INTO `user_collection` VALUES (1,1,1,'2026-06-01 03:25:00'),(2,1,2,'2026-06-03 11:35:00'),(3,4,1,'2026-06-02 08:10:00'),(4,4,3,'2026-06-04 05:50:00');
/*!40000 ALTER TABLE `user_collection` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping events for database 'CityPulse'
--

--
-- Dumping routines for database 'CityPulse'
--

--
-- Current Database: `CityPulse`
--

USE `CityPulse`;

--
-- Final view structure for view `poi_stats`
--

/*!50001 DROP VIEW IF EXISTS `poi_stats`*/;
/*!50001 SET @saved_cs_client          = @@character_set_client */;
/*!50001 SET @saved_cs_results         = @@character_set_results */;
/*!50001 SET @saved_col_connection     = @@collation_connection */;
/*!50001 SET character_set_client      = utf8mb4 */;
/*!50001 SET character_set_results     = utf8mb4 */;
/*!50001 SET collation_connection      = utf8mb4_0900_ai_ci */;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`root`@`localhost` SQL SECURITY DEFINER */
/*!50001 VIEW `poi_stats` AS select `p`.`poi_id` AS `poi_id`,`p`.`poi_name` AS `poi_name`,count(distinct `rp`.`route_id`) AS `route_count`,count(distinct (case when (`r`.`status` = 'published') then `rp`.`route_id` end)) AS `published_route_count`,count(distinct `rp`.`route_id`) AS `visit_count` from ((`poi` `p` left join `route_poi` `rp` on((`p`.`poi_id` = `rp`.`poi_id`))) left join `route` `r` on((`rp`.`route_id` = `r`.`route_id`))) group by `p`.`poi_id`,`p`.`poi_name` */;
/*!50001 SET character_set_client      = @saved_cs_client */;
/*!50001 SET character_set_results     = @saved_cs_results */;
/*!50001 SET collation_connection      = @saved_col_connection */;

--
-- Final view structure for view `route_stats`
--

/*!50001 DROP VIEW IF EXISTS `route_stats`*/;
/*!50001 SET @saved_cs_client          = @@character_set_client */;
/*!50001 SET @saved_cs_results         = @@character_set_results */;
/*!50001 SET @saved_col_connection     = @@collation_connection */;
/*!50001 SET character_set_client      = utf8mb4 */;
/*!50001 SET character_set_results     = utf8mb4 */;
/*!50001 SET collation_connection      = utf8mb4_0900_ai_ci */;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`root`@`localhost` SQL SECURITY DEFINER */
/*!50001 VIEW `route_stats` AS select `r`.`route_id` AS `route_id`,`r`.`route_name` AS `route_name`,count(distinct `rvl`.`view_id`) AS `view_count`,count(distinct `uc`.`collection_id`) AS `collect_count`,count(distinct `rev`.`review_id`) AS `review_count`,coalesce(round(avg(`rev`.`rating`),2),0) AS `avg_rating`,coalesce(min(`rev`.`rating`),0) AS `min_rating`,coalesce(max(`rev`.`rating`),0) AS `max_rating`,round((((count(distinct `rvl`.`view_id`) * 0.3) + (count(distinct `uc`.`collection_id`) * 0.5)) + ((coalesce(avg(`rev`.`rating`),0) * 100) * 0.2)),2) AS `popularity_score` from (((`route` `r` left join `route_view_log` `rvl` on((`r`.`route_id` = `rvl`.`route_id`))) left join `user_collection` `uc` on((`r`.`route_id` = `uc`.`route_id`))) left join `review` `rev` on((`r`.`route_id` = `rev`.`route_id`))) group by `r`.`route_id`,`r`.`route_name` */;
/*!50001 SET character_set_client      = @saved_cs_client */;
/*!50001 SET character_set_results     = @saved_cs_results */;
/*!50001 SET collation_connection      = @saved_col_connection */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-06-15 23:31:36

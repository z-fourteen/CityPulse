-- Simplify user roles to user/admin and move former editors to normal users.

SET NAMES utf8mb4;

UPDATE `User`
SET `role` = 'user'
WHERE `role` = 'editor';

ALTER TABLE `User`
MODIFY COLUMN `role` ENUM('user', 'admin') NOT NULL DEFAULT 'user';

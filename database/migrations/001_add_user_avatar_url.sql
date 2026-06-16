USE `CityPulse`;

ALTER TABLE `User`
    ADD COLUMN `avatar_url` VARCHAR(255) NULL AFTER `phone_number`;

-- My Little Life — MySQL Database Schema
-- Compatible with MySQL 8.0+ (utf8mb4_unicode_ci)

CREATE DATABASE IF NOT EXISTS `my_little_life`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `my_little_life`;

-- 1. Users
CREATE TABLE IF NOT EXISTS `users` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `username` VARCHAR(50) NOT NULL UNIQUE,
  `email` VARCHAR(120) NOT NULL UNIQUE,
  `display_name` VARCHAR(80) NOT NULL,
  `password_hash` VARCHAR(255) NOT NULL,
  `profile_picture` VARCHAR(255) NULL,
  `bio` VARCHAR(300) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_users_username` (`username`),
  INDEX `idx_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. User Settings
CREATE TABLE IF NOT EXISTS `user_settings` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL UNIQUE,
  `theme_mode` ENUM('light', 'dark') NOT NULL DEFAULT 'light',
  `accent_color` VARCHAR(32) NOT NULL DEFAULT 'dusty_rose',
  `daily_reminder_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `reminder_time` VARCHAR(10) NOT NULL DEFAULT '20:00',
  `weekly_summary_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `currency_symbol` VARCHAR(8) NOT NULL DEFAULT '$',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT `fk_user_settings_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Wishlist Items
CREATE TABLE IF NOT EXISTS `wishlist_items` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `name` VARCHAR(140) NOT NULL,
  `description` TEXT NULL,
  `category` VARCHAR(60) NOT NULL DEFAULT 'Lifestyle',
  `estimated_price` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `saved_amount` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `priority` ENUM('Low', 'Medium', 'High') NOT NULL DEFAULT 'Medium',
  `status` ENUM('Want to Buy', 'Saving', 'Purchased') NOT NULL DEFAULT 'Want to Buy',
  `target_date` DATE NULL,
  `image_path` VARCHAR(255) NULL,
  `image_url` VARCHAR(500) NULL,
  `product_link` VARCHAR(500) NULL,
  `is_favorite` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_wishlist_user` (`user_id`),
  INDEX `idx_wishlist_status` (`status`),
  INDEX `idx_wishlist_target_date` (`target_date`),
  CONSTRAINT `fk_wishlist_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `chk_wishlist_prices`
    CHECK (`estimated_price` >= 0 AND `saved_amount` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Collection Categories
CREATE TABLE IF NOT EXISTS `collection_categories` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `slug` VARCHAR(90) NOT NULL,
  `icon` VARCHAR(40) NOT NULL DEFAULT 'sparkles',
  `color` VARCHAR(32) NOT NULL DEFAULT 'soft_pink',
  `is_default` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY `uq_collection_category_user_name` (`user_id`, `name`),
  INDEX `idx_collection_categories_user` (`user_id`),
  CONSTRAINT `fk_collection_categories_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Collection Items
CREATE TABLE IF NOT EXISTS `collection_items` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `category_id` INT NOT NULL,
  `title` VARCHAR(160) NOT NULL,
  `subtitle` VARCHAR(160) NULL,
  `description` TEXT NULL,
  `personal_notes` TEXT NULL,
  `rating` TINYINT UNSIGNED NULL,
  `cover_image` VARCHAR(255) NULL,
  `external_url` VARCHAR(500) NULL,
  `is_favorite` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_collection_items_user` (`user_id`),
  INDEX `idx_collection_items_category` (`category_id`),
  CONSTRAINT `fk_collection_items_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `fk_collection_items_category`
    FOREIGN KEY (`category_id`) REFERENCES `collection_categories` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `chk_collection_rating`
    CHECK (`rating` IS NULL OR (`rating` >= 1 AND `rating` <= 5))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Journal Entries
CREATE TABLE IF NOT EXISTS `journal_entries` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `title` VARCHAR(180) NOT NULL,
  `content` TEXT NOT NULL,
  `entry_date` DATE NOT NULL,
  `mood` ENUM('Happy', 'Excited', 'Calm', 'Grateful', 'Sad', 'Tired', 'Anxious') NOT NULL DEFAULT 'Calm',
  `tags` VARCHAR(255) NULL,
  `location` VARCHAR(120) NULL,
  `is_favorite` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_journal_user` (`user_id`),
  INDEX `idx_journal_entry_date` (`entry_date`),
  INDEX `idx_journal_mood` (`mood`),
  CONSTRAINT `fk_journal_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Journal Photos
CREATE TABLE IF NOT EXISTS `journal_photos` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `journal_id` INT NOT NULL,
  `user_id` INT NOT NULL,
  `image_path` VARCHAR(255) NOT NULL,
  `caption` VARCHAR(200) NULL,
  `sort_order` INT NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX `idx_journal_photos_entry` (`journal_id`),
  INDEX `idx_journal_photos_user` (`user_id`),
  CONSTRAINT `fk_journal_photos_entry`
    FOREIGN KEY (`journal_id`) REFERENCES `journal_entries` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `fk_journal_photos_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Mood Entries
CREATE TABLE IF NOT EXISTS `mood_entries` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `entry_date` DATE NOT NULL,
  `mood` ENUM('Happy', 'Excited', 'Calm', 'Grateful', 'Sad', 'Tired', 'Anxious') NOT NULL,
  `intensity` TINYINT UNSIGNED NOT NULL DEFAULT 3,
  `note` TEXT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uq_mood_user_date` (`user_id`, `entry_date`),
  INDEX `idx_mood_user` (`user_id`),
  INDEX `idx_mood_date` (`entry_date`),
  CONSTRAINT `fk_mood_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `chk_mood_intensity`
    CHECK (`intensity` >= 1 AND `intensity` <= 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Personal Events
CREATE TABLE IF NOT EXISTS `personal_events` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `title` VARCHAR(160) NOT NULL,
  `description` TEXT NULL,
  `event_date` DATE NOT NULL,
  `event_time` VARCHAR(10) NULL,
  `category` ENUM('Personal', 'Self-Care', 'Social', 'Reminder', 'Goal') NOT NULL DEFAULT 'Personal',
  `color_tag` VARCHAR(32) NOT NULL DEFAULT 'lavender',
  `is_completed` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `idx_events_user` (`user_id`),
  INDEX `idx_events_date` (`event_date`),
  CONSTRAINT `fk_events_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

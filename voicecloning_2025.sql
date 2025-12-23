-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1:3306
-- Generation Time: Apr 25, 2025 at 05:22 AM
-- Server version: 8.3.0
-- PHP Version: 8.3.6

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `voicecloning_2025`
--

-- --------------------------------------------------------

--
-- Table structure for table `voicecloning_2025_history`
--

DROP TABLE IF EXISTS `voicecloning_2025_history`;
CREATE TABLE IF NOT EXISTS `voicecloning_2025_history` (
  `id` int NOT NULL AUTO_INCREMENT,
  `uid` varchar(255) NOT NULL,
  `user_id` int NOT NULL,
  `input_audio_path` varchar(255) NOT NULL,
  `text_to_convert` text NOT NULL,
  `output_audio_path` varchar(255) NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uid` (`uid`),
  KEY `user_id` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=latin1;

-- --------------------------------------------------------

--
-- Table structure for table `voicecloning_2025_user`
--

DROP TABLE IF EXISTS `voicecloning_2025_user`;
CREATE TABLE IF NOT EXISTS `voicecloning_2025_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(255) NOT NULL,
  `email` varchar(255) NOT NULL,
  `password` varchar(255) NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=latin1;

--
-- Dumping data for table `voicecloning_2025_user`
--

INSERT INTO `voicecloning_2025_user` (`id`, `username`, `email`, `password`, `created_at`) VALUES
(1, 'user', 'user@user.com', 'scrypt:32768:8:1$AQK9fFkEBy4zaGHd$e0e5cecfa3139c5112b8baee33c4dfa1e2c86a0f19a8aa10abc038836650bda84157e5bbae2aaf4adf8cdeae1a70d30abff67e0f3d9eb23a1739e0a2e04370b7', '2025-04-24 18:52:57');

--
-- Constraints for dumped tables
--

--
-- Constraints for table `voicecloning_2025_history`
--
ALTER TABLE `voicecloning_2025_history`
  ADD CONSTRAINT `voicecloning_2025_history_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `voicecloning_2025_user` (`id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;

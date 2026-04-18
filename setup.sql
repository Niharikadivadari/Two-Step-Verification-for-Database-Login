-- STEP 1: Create the database
CREATE DATABASE IF NOT EXISTS auth_demo;
USE auth_demo;

-- STEP 2: Create the users table
-- id: Unique ID for each user
-- username: Unique username for login
-- password_hash: The hashed version of the password (never store plain text!)
-- otp_secret: The secret key used to generate 2FA codes
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL DEFAULT 'User',
    email VARCHAR(255) NOT NULL DEFAULT '',
    password_hash VARCHAR(255) NOT NULL,
    otp_secret VARCHAR(32) NOT NULL
);

-- If you already created the table, run this command:
-- ALTER TABLE users ADD COLUMN email VARCHAR(255) NOT NULL DEFAULT '' AFTER full_name;

-- STEP 3: Create a read-only user for post-login access
-- This is a security best practice: give the app only the permissions it needs.
CREATE USER IF NOT EXISTS 'auth_readonly'@'localhost' IDENTIFIED BY 'ReadOnlyPassword123';
GRANT SELECT ON auth_demo.* TO 'auth_readonly'@'localhost';
FLUSH PRIVILEGES;

-- Verification query
SELECT 'Database and table setup complete!' AS status;

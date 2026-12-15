-- Runs once, when the database volume is created. Used only by the test suite.
CREATE DATABASE IF NOT EXISTS godown_test;
GRANT ALL PRIVILEGES ON godown_test.* TO 'godown'@'%';

-- Existing Ticket Desk database only. Select ticket_booking (or your DB_NAME)
-- in Workbench, using an account with ALTER permission. No rows are removed.
SET @db := DATABASE();

SET @ddl := IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS
         WHERE TABLE_SCHEMA=@db AND TABLE_NAME='users' AND COLUMN_NAME='email_verified_at'),
  'SELECT ''users.email_verified_at already present'' AS migration_info',
  'ALTER TABLE users ADD COLUMN email_verified_at DATETIME NULL DEFAULT NULL'
);
PREPARE td_stmt FROM @ddl;
EXECUTE td_stmt;
DEALLOCATE PREPARE td_stmt;

SET @ddl := IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS
         WHERE TABLE_SCHEMA=@db AND TABLE_NAME='otp_challenges' AND COLUMN_NAME='purpose'),
  'SELECT ''otp_challenges.purpose already present'' AS migration_info',
  'ALTER TABLE otp_challenges ADD COLUMN purpose ENUM(''legacy'',''verify_email'',''admin_login'') NOT NULL DEFAULT ''legacy'''
);
PREPARE td_stmt FROM @ddl;
EXECUTE td_stmt;
DEALLOCATE PREPARE td_stmt;

SELECT TABLE_NAME, COLUMN_NAME
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA=@db
  AND ((TABLE_NAME='users' AND COLUMN_NAME='email_verified_at')
       OR (TABLE_NAME='otp_challenges' AND COLUMN_NAME='purpose'));

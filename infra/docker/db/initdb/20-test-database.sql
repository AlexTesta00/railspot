-- Runs once, when the database volume is created (docker-entrypoint-initdb.d).
-- The test suite empties and migrates its own database, so it never touches development data:
-- point RAILSPOT_TEST_DATABASE_URL at railspot_test, never at railspot.
CREATE DATABASE railspot_test;

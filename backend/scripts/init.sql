-- Initial development setup instructions
SELECT 'Initializing development database...' AS status;

-- Create user if not exists
DO
$$
BEGIN
   IF NOT EXISTS (
      SELECT FROM pg_catalog.pg_roles
      WHERE  rolname = 'microfund-admin') THEN

      CREATE USER "microfund-admin" WITH PASSWORD 'mypassword';
   END IF;
END
$$;

-- Grant all privileges on microfund database to microfund-admin user
GRANT ALL PRIVILEGES ON DATABASE microfund TO "microfund-admin";
GRANT ALL PRIVILEGES ON SCHEMA public TO "microfund-admin";

from uuid import uuid4
from datetime import datetime
from passlib.context import CryptContext
from cassandra.cluster import Cluster
import os

# Connection details (match docker-compose environment)
host = os.getenv("CASSANDRA_HOST", "cassandra")
port = int(os.getenv("CASSANDRA_PORT", "9042"))
keyspace = os.getenv("CASSANDRA_KEYSPACE", "est_sale")

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
admin_password = os.getenv("ADMIN_PASSWORD", "password123")

print(f"🚀 Connecting to Cassandra at {host}:{port} ...")
cluster = Cluster([host], port=port)
session = cluster.connect()

# Ensure keyspace exists
auth_query = f"""
CREATE KEYSPACE IF NOT EXISTS {keyspace}
WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}};
"""
session.execute(auth_query)
session.set_keyspace(keyspace)

# Ensure users table exists (same schema your app uses)
table_query = """
CREATE TABLE IF NOT EXISTS users (
    id uuid PRIMARY KEY,
    username text,
    email text,
    password_hash text,
    first_name text,
    last_name text,
    role text,
    is_active boolean,
    department text,
    student_id text,
    teacher_id text,
    created_at timestamp,
    updated_at timestamp
);
"""
session.execute(table_query)

# Insert admin user
uid = uuid4()
now = datetime.utcnow()

insert_q = session.prepare(
    """
    INSERT INTO users (
        id, username, email, password_hash, first_name, last_name, role,
        is_active, department, student_id, teacher_id, created_at, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) IF NOT EXISTS;
    """
)

session.execute(insert_q, (
    uid, "admin", "admin@example.com", pwd_ctx.hash(admin_password),
    "Admin", "User", "admin", True, None, None, None, now, now
))

print("✅ Admin user seeded: username=admin password=" + admin_password)
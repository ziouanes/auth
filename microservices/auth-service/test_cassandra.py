#!/usr/bin/env python3

from app.database.cassandra import cassandra_manager
import logging
import sys

# Set up logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                   stream=sys.stdout)
logger = logging.getLogger('cassandra-test')

def test_connection():
    """Test the connection to Cassandra"""
    try:
        # Connect to Cassandra using the manager
        session = cassandra_manager.get_session()
        
        # Test connection with a simple query
        rows = session.execute('SELECT cluster_name FROM system.local')
        cluster_name = rows[0].cluster_name
        
        logger.info(f"Successfully connected to Cassandra cluster: {cluster_name}")
        
        # Get the keyspace from environment or default
        keyspace = cassandra_manager._keyspace
        
        # Check if we can use the keyspace
        session.set_keyspace(keyspace)
        logger.info(f"Successfully connected to keyspace: {keyspace}")
        
        # Create users table for testing
        session.execute("""
            CREATE TABLE IF NOT EXISTS test_users (
                id UUID PRIMARY KEY,
                username TEXT,
                email TEXT,
                password_hash TEXT,
                created_at TIMESTAMP
            )
        """)
        
        logger.info("Table test_users created or verified")
        
        # Close connection
        cassandra_manager.close()
        
        return True
    except Exception as e:
        logger.error(f"Failed to connect to Cassandra: {str(e)}")
        return False

if __name__ == "__main__":
    if test_connection():
        print("Connection test successful!")
        sys.exit(0)
    else:
        print("Connection test failed!")
        sys.exit(1) 
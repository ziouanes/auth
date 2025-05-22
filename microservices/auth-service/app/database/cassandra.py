from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
import os
import time
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CassandraManager:
    _instance: Optional['CassandraManager'] = None
    _session = None
    _cluster = None
    _keyspace = None
    _max_retries = 10
    _retry_delay = 5  # seconds

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CassandraManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if self._keyspace is None:
            self._keyspace = os.getenv('CASSANDRA_KEYSPACE', 'est_sale')

    def connect(self):
        """Connect to Cassandra cluster with retry logic"""
        retries = 0
        while retries < self._max_retries:
            try:
                # Get Cassandra connection details from environment variables
                cassandra_host = os.getenv('CASSANDRA_HOST', 'cassandra')
                cassandra_port = int(os.getenv('CASSANDRA_PORT', '9042'))
                cassandra_username = os.getenv('CASSANDRA_USERNAME', 'cassandra')
                cassandra_password = os.getenv('CASSANDRA_PASSWORD', 'cassandra')

                logger.info(f"Attempting to connect to Cassandra at {cassandra_host}:{cassandra_port}")

                # Create auth provider if credentials are provided
                auth_provider = None
                if cassandra_username and cassandra_password:
                    auth_provider = PlainTextAuthProvider(
                        username=cassandra_username,
                        password=cassandra_password
                    )

                # Connect to cluster with explicit host - using simpler construction
                connection_kwargs = {
                    'contact_points': [cassandra_host],
                    'port': cassandra_port,
                }
                
                if auth_provider:
                    connection_kwargs['auth_provider'] = auth_provider

                self._cluster = Cluster(**connection_kwargs)

                # Create session
                self._session = self._cluster.connect()
                logger.info(f"Successfully connected to Cassandra at {cassandra_host}:{cassandra_port}")

                # Create keyspace if it doesn't exist
                self._create_keyspace()

                # Use the keyspace
                self._session.set_keyspace(self._keyspace)
                logger.info(f"Using keyspace: {self._keyspace}")

                return self._session

            except Exception as e:
                retries += 1
                logger.warning(f"Attempt {retries}/{self._max_retries} failed: {str(e)}")
                if retries < self._max_retries:
                    logger.info(f"Retrying in {self._retry_delay} seconds...")
                    time.sleep(self._retry_delay)
                else:
                    logger.error("Max retries reached. Could not connect to Cassandra.")
                    raise

    def _create_keyspace(self):
        """Create the keyspace if it doesn't exist"""
        self._session.execute(f"""
            CREATE KEYSPACE IF NOT EXISTS {self._keyspace}
            WITH replication = {{
                'class': 'SimpleStrategy',
                'replication_factor': 1
            }}
        """)
        logger.info(f"Created or verified keyspace: {self._keyspace}")

    def get_session(self):
        """Get the Cassandra session"""
        if self._session is None:
            self.connect()
        return self._session

    def close(self):
        """Close the Cassandra session"""
        if self._cluster is not None:
            self._cluster.shutdown()
            self._session = None
            self._cluster = None
            logger.info("Cassandra connection closed")

# Create a global instance
cassandra_manager = CassandraManager() 
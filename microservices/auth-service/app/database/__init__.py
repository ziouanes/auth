# Database initialization
import os
import logging
import time
from .cassandra import cassandra_manager

logger = logging.getLogger(__name__)

def setup_database():
    """Set up the database connection and create tables"""
    try:
        # Connect to Cassandra using the manager
        session = cassandra_manager.get_session()
        logger.info("Database connection established")
        return True
    except Exception as e:
        logger.error(f"Failed to connect to Cassandra: {str(e)}")
        return False 
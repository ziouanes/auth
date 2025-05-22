#!/usr/bin/env python3
import os
import time
import logging
from keycloak import KeycloakAdmin

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Keycloak settings
KEYCLOAK_SERVER_URL = os.getenv("KEYCLOAK_SERVER_URL", "http://keycloak:8080")
KEYCLOAK_ADMIN_USERNAME = os.getenv("KEYCLOAK_ADMIN", "admin")
KEYCLOAK_ADMIN_PASSWORD = os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "est-sale")
KEYCLOAK_CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "est-sale-client")

def init_keycloak():
    """Initialize Keycloak with EST Salé realm and client settings"""
    
    # Allow time for Keycloak to fully start
    logger.info("Waiting for Keycloak server to start...")
    time.sleep(10)
    
    try:
        # Connect to Keycloak admin
        logger.info(f"Connecting to Keycloak at {KEYCLOAK_SERVER_URL}")
        keycloak_admin = KeycloakAdmin(
            server_url=KEYCLOAK_SERVER_URL,
            username=KEYCLOAK_ADMIN_USERNAME,
            password=KEYCLOAK_ADMIN_PASSWORD,
            realm_name="master",
            verify=False
        )
        logger.info("Connected to Keycloak admin")
        
        # Check if realm already exists
        realms = keycloak_admin.get_realms()
        realm_exists = any(realm['realm'] == KEYCLOAK_REALM for realm in realms)
        
        if not realm_exists:
            # Create realm with minimal configuration
            logger.info(f"Creating realm '{KEYCLOAK_REALM}'")
            keycloak_admin.create_realm(
                payload={
                    "realm": KEYCLOAK_REALM,
                    "enabled": True
                }
            )
            logger.info(f"Created realm '{KEYCLOAK_REALM}'")
        else:
            logger.info(f"Realm '{KEYCLOAK_REALM}' already exists")
            
        # Switch to the new realm
        keycloak_admin.realm_name = KEYCLOAK_REALM
        
        # Create client if it doesn't exist
        clients = keycloak_admin.get_clients()
        client_exists = any(client['clientId'] == KEYCLOAK_CLIENT_ID for client in clients)
        
        if not client_exists:
            # Create client with minimal configuration
            logger.info(f"Creating client '{KEYCLOAK_CLIENT_ID}'")
            client_id = keycloak_admin.create_client(
                payload={
                    "clientId": KEYCLOAK_CLIENT_ID,
                    "enabled": True,
                    "redirectUris": ["*"],
                    "protocol": "openid-connect",
                    "publicClient": False,
                    "directAccessGrantsEnabled": True,
                    "serviceAccountsEnabled": True,
                    "authorizationServicesEnabled": True,
                    "standardFlowEnabled": True
                }
            )
            logger.info(f"Created client '{KEYCLOAK_CLIENT_ID}'")
            
            # Get client secret
            client = keycloak_admin.get_client(client_id)
            client_secret = keycloak_admin.get_client_secrets(client_id)
            logger.info(f"Client secret: {client_secret['value']}")
            print(f"\nIMPORTANT: Add this client secret to your environment variables:")
            print(f"KEYCLOAK_CLIENT_SECRET={client_secret['value']}\n")
        else:
            logger.info(f"Client '{KEYCLOAK_CLIENT_ID}' already exists")
            # Get existing client ID
            client = next(c for c in clients if c['clientId'] == KEYCLOAK_CLIENT_ID)
            client_id = client['id']
            
            # Get client secret
            client_secret = keycloak_admin.get_client_secrets(client_id)
            logger.info(f"Client secret: {client_secret['value']}")
            print(f"\nIMPORTANT: Add this client secret to your environment variables:")
            print(f"KEYCLOAK_CLIENT_SECRET={client_secret['value']}\n")
            
        # Create test users
        logger.info("Creating test users")
        try:
            keycloak_admin.create_user({
                "username": "student1",
                "email": "student1@est-sale.ma",
                "enabled": True,
                "credentials": [{
                    "type": "password",
                    "value": "password123",
                    "temporary": False
                }]
            })
            logger.info("Created student1 user")
        except Exception as e:
            logger.info(f"Student1 user creation error: {e}")
            
        try:
            keycloak_admin.create_user({
                "username": "teacher1",
                "email": "teacher1@est-sale.ma",
                "enabled": True,
                "credentials": [{
                    "type": "password",
                    "value": "password123",
                    "temporary": False
                }]
            })
            logger.info("Created teacher1 user")
        except Exception as e:
            logger.info(f"Teacher1 user creation error: {e}")
            
        logger.info("Keycloak initialization completed successfully")
        
    except Exception as e:
        logger.error(f"Keycloak initialization failed: {e}")
        raise

if __name__ == "__main__":
    init_keycloak() 
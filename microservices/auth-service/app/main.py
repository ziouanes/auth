from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, HTTPBearer, HTTPAuthorizationCredentials
import httpx
from jose import JWTError, jwt
from datetime import datetime
import os
import logging
from app.database.cassandra import cassandra_manager
from app.models.user import UserCreate, UserResponse
from app.repositories.user_repository import UserRepository

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Auth Service")

# Initialize database connection
try:
    # Get Cassandra connection using the manager
    session = cassandra_manager.get_session()
    logger.info("Connected to Cassandra cluster")
    
    # Create users table
    session.execute("""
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
        )
    """)
    logger.info("Table users created or verified")
    
    # Create indexes
    session.execute("CREATE INDEX IF NOT EXISTS ON users(username)")
    session.execute("CREATE INDEX IF NOT EXISTS ON users(email)")
    
    logger.info("Database initialized successfully")
except Exception as e:
    logger.error(f"Failed to connect to Cassandra: {str(e)}")
    session = None

# Initialize repositories
user_repository = UserRepository(session)  # Pass the session to the repository

# Keycloak-based authentication
# Keycloak / OAuth2 configuration
KEYCLOAK_SERVER_URL = os.getenv("KEYCLOAK_SERVER_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "est-sale")
KEYCLOAK_CLIENT_ID = os.getenv("KEYCLOAK_CLIENT_ID", "est-sale-client")
KEYCLOAK_CLIENT_SECRET = os.getenv("KEYCLOAK_CLIENT_SECRET", "")

ISSUER = f"{KEYCLOAK_SERVER_URL}/realms/{KEYCLOAK_REALM}"
JWKS_URL = f"{ISSUER}/protocol/openid-connect/certs"

# Cached JWKS
JWKS: dict | None = None

# Bearer auth for protected routes
jwt_scheme = HTTPBearer()

# ------------------------------------------------------------
# Helper: fetch JWKS once at startup
# ------------------------------------------------------------


async def fetch_jwks():
    global JWKS
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(JWKS_URL, timeout=10)
            resp.raise_for_status()
            JWKS = resp.json()
            logger.info("JWKS fetched from Keycloak")
    except Exception as e:
        logger.error(f"Failed to fetch JWKS: {e}")
        JWKS = None

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(jwt_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if JWKS is None:
        raise credentials_exception

    token = credentials.credentials
    try:
        # Select the correct key based on "kid"
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        key_dict = next((k for k in JWKS["keys"] if k["kid"] == kid), None)
        if not key_dict:
            raise credentials_exception

        # Build the public key from JWKS components
        from jose.backends.rsa_backend import RSAKey
        from jose.constants import ALGORITHMS
        
        public_key = RSAKey(key_dict, ALGORITHMS.RS256).public_key()
        
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=KEYCLOAK_CLIENT_ID,
            issuer=ISSUER,
        )
    except JWTError as e:
        logger.error(f"JWT validation error: {e}")
        raise credentials_exception

    username: str = payload.get("preferred_username") or payload.get("sub")
    if username is None:
        raise credentials_exception

    # Fetch additional profile data from Cassandra (optional)
    user = user_repository.get_user_by_username(username)
    if user is None:
        # If user profile not found, build minimal response from token
        return {"username": username, "token_payload": payload}
    return user

# -----------------------------------------------------------------
# Login endpoint – proxy Resource Owner Password flow to Keycloak
# -----------------------------------------------------------------


@app.post("/auth/login")
async def keycloak_login(form_data: OAuth2PasswordRequestForm = Depends()):
    token_endpoint = f"{ISSUER}/protocol/openid-connect/token"
    data = {
        "grant_type": "password",
        "client_id": KEYCLOAK_CLIENT_ID,
        "client_secret": KEYCLOAK_CLIENT_SECRET,
        "username": form_data.username,
        "password": form_data.password,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    async with httpx.AsyncClient() as client:
        resp = await client.post(token_endpoint, data=data, headers=headers)
    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return resp.json()

@app.post("/users/", response_model=UserResponse)
async def create_user(user: UserCreate):
    # Check if username or email already exists
    if user_repository.get_user_by_username(user.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    if user_repository.get_user_by_email(user.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    return user_repository.create_user(user)

@app.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: UserResponse = Depends(get_current_user)):
    return current_user

@app.get("/users/{user_id}", response_model=UserResponse)
async def read_user(user_id: str, current_user: UserResponse = Depends(get_current_user)):
    user = user_repository.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@app.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_data: dict,
    current_user: UserResponse = Depends(get_current_user)
):
    # Only allow users to update their own profile or admins to update any profile
    if current_user.id != user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this user"
        )
    
    updated_user = user_repository.update_user(user_id, user_data)
    if updated_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return updated_user

@app.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: UserResponse = Depends(get_current_user)
):
    # Only allow admins to delete users
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete users"
        )
    
    if not user_repository.delete_user(user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return {"message": "User deleted successfully"}

# Add FastAPI lifecycle events to handle database connection
@app.on_event("startup")
async def startup_db_client():
    logger.info("Starting up database connection")
    if not cassandra_manager.get_session():
        cassandra_manager.connect()
    await fetch_jwks()

@app.on_event("shutdown")
async def shutdown_db_client():
    logger.info("Shutting down database connection")
    cassandra_manager.close() 
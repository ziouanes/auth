from typing import Optional, List
from uuid import uuid4, UUID
from datetime import datetime
from passlib.context import CryptContext
from app.models.user import UserCreate, UserResponse

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserRepository:
    def __init__(self, session):
        self.session = session  # Store the Cassandra session
    
    def create_user(self, user_data: UserCreate) -> UserResponse:
        """Create a new user in Cassandra"""
        user_id = uuid4()
        
        # Prepare the insert statement
        query = """
            INSERT INTO users (
                id, username, email, password_hash, 
                first_name, last_name, role, is_active, 
                department, student_id, teacher_id, created_at, updated_at
            )
            VALUES (
                %s, %s, %s, %s, 
                %s, %s, %s, %s, 
                %s, %s, %s, %s, %s
            )
        """
        
        # Current timestamp
        now = datetime.utcnow()
        
        # Execute the insert
        self.session.execute(
            query, 
            (
                user_id, 
                user_data.username, 
                user_data.email, 
                pwd_context.hash(user_data.password), 
                user_data.first_name, 
                user_data.last_name, 
                user_data.role,
                True,  # is_active
                user_data.department,
                user_data.student_id,
                user_data.teacher_id,
                now,
                now
            )
        )
        
        # Return the created user
        return UserResponse(
            id=str(user_id),
            username=user_data.username,
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            role=user_data.role,
            department=user_data.department,
            student_id=user_data.student_id,
            teacher_id=user_data.teacher_id,
            is_active=True,
            created_at=now,
            updated_at=now
        )

    def get_user_by_username(self, username: str) -> Optional[UserResponse]:
        """Get a user by username"""
        try:
            # Query by username (using the index)
            query = "SELECT * FROM users WHERE username = %s ALLOW FILTERING"
            result = self.session.execute(query, (username,))
            
            # Get the first row (if any)
            user_row = result.one()
            if not user_row:
                return None
                
            # Convert to UserResponse
            return self._row_to_user_response(user_row)
        except Exception as e:
            print(f"Error getting user by username: {str(e)}")
            return None

    def get_user_by_email(self, email: str) -> Optional[UserResponse]:
        """Get a user by email"""
        try:
            # Query by email (using the index)
            query = "SELECT * FROM users WHERE email = %s ALLOW FILTERING"
            result = self.session.execute(query, (email,))
            
            # Get the first row (if any)
            user_row = result.one()
            if not user_row:
                return None
                
            # Convert to UserResponse
            return self._row_to_user_response(user_row)
        except Exception as e:
            print(f"Error getting user by email: {str(e)}")
            return None

    def get_user_by_id(self, user_id: str) -> Optional[UserResponse]:
        """Get a user by ID"""
        try:
            # Parse the UUID
            id_uuid = UUID(user_id)
            
            # Query by primary key
            query = "SELECT * FROM users WHERE id = %s"
            result = self.session.execute(query, (id_uuid,))
            
            # Get the first row (if any)
            user_row = result.one()
            if not user_row:
                return None
                
            # Convert to UserResponse
            return self._row_to_user_response(user_row)
        except Exception as e:
            print(f"Error getting user by ID: {str(e)}")
            return None

    def get_all_users(self) -> List[UserResponse]:
        """Get all users"""
        try:
            # Query all users
            query = "SELECT * FROM users"
            result = self.session.execute(query)
            
            # Convert all rows to UserResponse objects
            return [self._row_to_user_response(row) for row in result]
        except Exception as e:
            print(f"Error getting all users: {str(e)}")
            return []

    def update_user(self, user_id: str, user_data: dict) -> Optional[UserResponse]:
        """Update a user"""
        try:
            # Parse the UUID
            id_uuid = UUID(user_id)
            
            # First, get the current user
            query = "SELECT * FROM users WHERE id = %s"
            result = self.session.execute(query, (id_uuid,))
            user_row = result.one()
            
            if not user_row:
                return None
                
            # Prepare update fields and values
            update_fields = []
            update_values = []
            
            # Handle special password field
            if 'password' in user_data:
                update_fields.append("password_hash = %s")
                update_values.append(pwd_context.hash(user_data['password']))
                
            # Handle all other fields
            for key, value in user_data.items():
                if key != 'password' and hasattr(user_row, key):
                    update_fields.append(f"{key} = %s")
                    update_values.append(value)
            
            # Always update the updated_at timestamp
            now = datetime.utcnow()
            update_fields.append("updated_at = %s")
            update_values.append(now)
            
            # Add the primary key for the WHERE clause
            update_values.append(id_uuid)
            
            # Construct the update query
            update_query = f"UPDATE users SET {', '.join(update_fields)} WHERE id = %s"
            
            # Execute the update
            self.session.execute(update_query, update_values)
            
            # Get the updated user
            result = self.session.execute(query, (id_uuid,))
            updated_user = result.one()
            
            return self._row_to_user_response(updated_user)
        except Exception as e:
            print(f"Error updating user: {str(e)}")
            return None

    def delete_user(self, user_id: str) -> bool:
        """Delete a user"""
        try:
            # Parse the UUID
            id_uuid = UUID(user_id)
            
            # Delete the user
            query = "DELETE FROM users WHERE id = %s"
            self.session.execute(query, (id_uuid,))
            
            return True
        except Exception as e:
            print(f"Error deleting user: {str(e)}")
            return False

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return pwd_context.verify(plain_password, hashed_password)

    def _row_to_user_response(self, row) -> UserResponse:
        """Convert a Cassandra row to a UserResponse"""
        return UserResponse(
            id=str(row.id),
            username=row.username,
            email=row.email,
            first_name=row.first_name,
            last_name=row.last_name,
            role=row.role,
            department=row.department,
            student_id=row.student_id,
            teacher_id=row.teacher_id,
            is_active=row.is_active,
            created_at=row.created_at,
            updated_at=row.updated_at
        )

    def _get_row_by_username(self, username: str):
        """Internal helper: get raw Cassandra row (includes password_hash)"""
        query = "SELECT * FROM users WHERE username = %s ALLOW FILTERING"
        result = self.session.execute(query, (username,))
        return result.one()

    def authenticate_user(self, username: str, password: str) -> Optional[UserResponse]:
        """Return UserResponse if credentials are correct else None"""
        row = self._get_row_by_username(username)
        if not row:
            return None
        if not self.verify_password(password, row.password_hash):
            return None
        return self._row_to_user_response(row) 
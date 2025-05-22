from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr
from uuid import UUID

# Pydantic models for API requests/responses
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    role: str
    department: Optional[str] = None
    student_id: Optional[str] = None
    teacher_id: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    first_name: str
    last_name: str
    role: str
    department: Optional[str] = None
    student_id: Optional[str] = None
    teacher_id: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime 
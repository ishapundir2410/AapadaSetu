from pydantic import BaseModel, EmailStr

class UserSignup(BaseModel):
    email: EmailStr
    password: str
    role: str = "User"

class UserLogin(BaseModel):
    email: EmailStr
    password: str
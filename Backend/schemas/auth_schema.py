from pydantic import BaseModel, EmailStr, Field, field_validator
from pydantic_core import PydanticCustomError


class UserRegister(BaseModel):

    name: str = Field(min_length=2, max_length=100)

    email: EmailStr

    password: str = Field(max_length=128)

    @field_validator("password")
    @classmethod
    def validate_password(cls, password: str) -> str:
        missing = []

        if len(password) < 8:
            missing.append("at least 8 characters")
        if not any(character.islower() for character in password):
            missing.append("a lowercase letter")
        if not any(character.isupper() for character in password):
            missing.append("an uppercase letter")
        if not any(character.isdigit() for character in password):
            missing.append("a number")
        if not any(not character.isalnum() for character in password):
            missing.append("a special character")

        if missing:
            raise PydanticCustomError(
                "password_strength",
                "Password must include " + ", ".join(missing) + "."
            )

        return password


class UserLogin(BaseModel):

    email: EmailStr

    password: str


class RegistrationOTPVerify(BaseModel):

    email: EmailStr

    otp: str = Field(pattern=r"^\d{6}$")


class TokenResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"


class UserResponse(BaseModel):

    id: int

    name: str

    email: EmailStr

    class Config:
        from_attributes = True
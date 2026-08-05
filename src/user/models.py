from sqlalchemy import Column, Integer, String 
from src.utils.db import Base

class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name=Column(String(100), nullable=False)
    username = Column(String, nullable=False, unique=True)
    email = Column(String)
    hash_password = Column(String, nullable=False)

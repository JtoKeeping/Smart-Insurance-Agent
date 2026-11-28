from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column
from app.common.models import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
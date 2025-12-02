# server/model.py
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy import (
    Column, Integer, String, Float, Date, Table, ForeignKey, Text, Boolean
)
import datetime

Base = declarative_base()

# Association tables
song_roles = Table(
    "song_roles",
    Base.metadata,
    Column("song_id", Integer, ForeignKey("songs.id"), primary_key=True),
    Column("role_id", Integer, ForeignKey("roles.id"), primary_key=True),
)

# Students ↔ Roles assignment (many-to-many with extra fields)
class RoleAssignment(Base):
    __tablename__ = "role_assignments"
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    order_index = Column(Integer, nullable=True)  # for ordering in program
    is_group_member = Column(Boolean, default=False)  # grouped roles vs named roles

    student = relationship("Student", back_populates="assignments")
    role = relationship("Role", back_populates="assignments")


class Show(Base):
    __tablename__ = "shows"
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    subtitle = Column(String)
    cover_img = Column(String)        # path or URL
    slug = Column(String, unique=True, nullable=False)
    location = Column(String)
    price = Column(Float)
    copyright = Column(String)
    notes = Column(Text)
    thanks = Column(Text)

    dates = relationship("PerformanceDate", back_populates="show", cascade="all, delete-orphan")
    roles = relationship("Role", back_populates="show", cascade="all, delete-orphan")
    crew_members = relationship("CrewMember", back_populates="show", cascade="all, delete-orphan")
    creative_team = relationship("CreativeTeamMember", back_populates="show", cascade="all, delete-orphan")
    songs = relationship("Song", back_populates="show", cascade="all, delete-orphan")
    


class PerformanceDate(Base):
    __tablename__ = "performance_dates"
    id = Column(Integer, primary_key=True)
    show_id = Column(Integer, ForeignKey("shows.id"), nullable=False)
    date = Column(Date, nullable=False)

    show = relationship("Show", back_populates="dates")


class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    sex = Column(String)
    year = Column(String)

    assignments = relationship("RoleAssignment", back_populates="student", cascade="all, delete-orphan")
    # convenience relationship to roles through RoleAssignment:
    @property
    def roles(self):
        return [a.role for a in self.assignments]


class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)  # e.g. "Juno", "Gulls", "Mersistes"
    is_group = Column(Boolean, default=False)  # grouped role (many students) vs single role
    show_id = Column(Integer, ForeignKey("shows.id"), nullable=False)

    show = relationship("Show", back_populates="roles")
    assignments = relationship("RoleAssignment", back_populates="role", cascade="all, delete-orphan")
    songs = relationship("Song", secondary=song_roles, back_populates="performers")


class CrewMember(Base):
    __tablename__ = "crew_members"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=True)
    position = Column(String, nullable=True)
    show_id = Column(Integer, ForeignKey("shows.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=True)
    student = relationship("Student")
    show = relationship("Show", back_populates="crew_members")


class CreativeTeamMember(Base):
    __tablename__ = "creative_team"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    show_id = Column(Integer, ForeignKey("shows.id"))
    show = relationship("Show", back_populates="creative_team")


class Song(Base):
    __tablename__ = "songs"
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    act_number = Column(Integer, default=1)
    show_id = Column(Integer, ForeignKey("shows.id"))
    show = relationship("Show", back_populates="songs")
    performers = relationship("Role", secondary=song_roles, back_populates="songs")

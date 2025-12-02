# server/logic.py
from sqlalchemy.orm import Session
from .model import (
    Show, PerformanceDate, Student, Role, RoleAssignment,
    CrewMember, CreativeTeamMember, Song
)
import csv
import pathlib
from datetime import datetime
import re
from sqlalchemy.exc import NoResultFound

def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    return text

def add_show(
    session: Session,
    title: str,
    subtitle: str = None,
    cover_img: str = None,
    dates: list = None,
    location: str = None,
    price: float = None,
    copyright: str = None,
    notes: str = None,
    thanks: str = None,   # <-- added
) -> Show:
    slug = slugify(title)
    # ensure unique slug (append number if needed)
    base = slug
    i = 1
    while session.query(Show).filter_by(slug=slug).first():
        i += 1
        slug = f"{base}-{i}"

    show = Show(
        title=title,
        subtitle=subtitle,
        cover_img=cover_img,
        slug=slug,
        location=location,
        price=price,
        copyright=copyright,
        notes=notes,
        thanks=thanks,   # <-- added
    )

    session.add(show)
    session.flush()

    # add dates if provided (list of YYYY-MM-DD strings or date objects)
    if dates:
        for d in dates:
            if isinstance(d, str):
                dt = datetime.fromisoformat(d).date()
            else:
                dt = d
            session.add(PerformanceDate(show_id=show.id, date=dt))

    session.commit()
    return show

def get_show_by_slug(session: Session, slug: str) -> Show | None:
    return session.query(Show).filter_by(slug=slug).first()

def load_students_from_csv(session: Session, csv_path: pathlib.Path) -> int:
    count = 0
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("name") or row.get("Name")
            sex = row.get("sex") or row.get("Sex") or None
            year = row.get("year") or row.get("Year") or None
            if not name:
                continue
            # skip dupes by name (simple)
            if session.query(Student).filter_by(name=name).first():
                continue
            student = Student(name=name.strip(), sex=sex, year=year)
            session.add(student)
            count += 1
    session.commit()
    return count

def add_role(session: Session, show_id: int, name: str, is_group: bool = False) -> Role:
    role = Role(name=name, is_group=is_group, show_id=show_id)
    session.add(role)
    session.commit()
    return role

def assign_student_to_role(session: Session, student_id: int, role_id: int, order_index: int = None, is_group_member: bool = False) -> RoleAssignment:
    # prevent duplicate assignment
    exists = session.query(RoleAssignment).filter_by(student_id=student_id, role_id=role_id).first()
    if exists:
        return exists
    assn = RoleAssignment(student_id=student_id, role_id=role_id, order_index=order_index, is_group_member=is_group_member)
    session.add(assn)
    session.commit()
    return assn

def add_crew_member(session: Session, show_id: int, name: str, position: str = None, student_id: int = None):
    crew = CrewMember(name=name, position=position, show_id=show_id, student_id=student_id)
    session.add(crew)
    session.commit()
    return crew


def add_creative_member(session: Session, show_id: int, name: str, role: str):
    mem = CreativeTeamMember(name=name, role=role, show_id=show_id)
    session.add(mem)
    session.commit()
    return mem

def add_song(session: Session, show_id: int, title: str, act_number: int = 1, role_ids: list[int] = None):
    song = Song(title=title, act_number=act_number, show_id=show_id)
    session.add(song)
    session.flush()
    if role_ids:
        for rid in role_ids:
            role = session.query(Role).get(rid)
            if role:
                song.performers.append(role)
    session.commit()
    return song

# ================ Delete Operations =================

def delete_show(session: Session, show_id: int) -> bool:
    show = session.get(Show, show_id)
    if not show:
        return False
    session.delete(show)
    session.commit()
    return True

def delete_performance_date(session: Session, date_id: int) -> bool:
    date = session.get(PerformanceDate, date_id)
    if not date:
        return False
    session.delete(date)
    session.commit()
    return True


def delete_role(session: Session, role_id: int) -> bool:
    role = session.get(Role, role_id)
    if not role:
        return False
    session.delete(role)
    session.commit()
    return True


def delete_role_assignment(session: Session, assignment_id: int) -> bool:
    assn = session.get(RoleAssignment, assignment_id)
    if not assn:
        return False
    session.delete(assn)
    session.commit()
    return True

def delete_creative_member(session: Session, member_id: int) -> bool:
    mem = session.get(CreativeTeamMember, member_id)
    if not mem:
        return False
    session.delete(mem)
    session.commit()
    return True


def delete_song(session: Session, song_id: int) -> bool:
    song = session.get(Song, song_id)
    if not song:
        return False
    session.delete(song)
    session.commit()
    return True

def delete_crew_member(session: Session, crew_id: int) -> bool:
    crew = session.get(CrewMember, crew_id)
    if not crew:
        return False
    session.delete(crew)
    session.commit()
    return True
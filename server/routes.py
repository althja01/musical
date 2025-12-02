# server/routes.py
from flask import Blueprint, render_template, request, redirect, url_for, abort, current_app
from pathlib import Path
from .crud_sqlalchemy import get_session, init_db
from .logic import (
    add_show, load_students_from_csv, add_role, assign_student_to_role,
    add_crew_member, add_creative_member, add_song, get_show_by_slug, delete_show, delete_song,
    delete_crew_member, delete_role_assignment, delete_creative_member
)
from .model import Show, Student, Role, RoleAssignment, Song, CrewMember, CreativeTeamMember, PerformanceDate
import pathlib
from collections import defaultdict
from datetime import datetime, date
from werkzeug.utils import secure_filename
import os

view = Blueprint("view", __name__, url_prefix="/view")
edit = Blueprint("edit", __name__, url_prefix="/edit")

def register_home_route(app):
    @app.route("/")
    def home():
        return render_template("index.jinja")

# ---------- VIEW routes ----------

@view.route("/shows")
def show_list():
    session = get_session()
    shows = session.query(Show).order_by(Show.title).all()
    return render_template("show_list.jinja", shows=shows)

@view.route("/<slug>")
def show_detail(slug):
    session = get_session()
    show = get_show_by_slug(session, slug)
    crew_by_position = defaultdict(list)
    for c in show.crew_members:
        pos = c.position or "Crew"
        crew_by_position[pos].append(c.name)
    team_by_role = defaultdict(list)
    for t in show.creative_team:
        role = t.role or "Team"
        team_by_role[role].append(t.name)
    if not show:
        abort(404)
    return render_template("show_playbill.jinja", show=show, crew_by_position=crew_by_position, team_by_role=team_by_role)


# ---------- EDIT routes ----------

@edit.route("/")
def edit_home():
    return render_template("edit_home.jinja", shows = get_session().query(Show).order_by(Show.title).all())

@edit.route("/init-db")
def init_database():
    init_db()
    return "DB initialized."

@edit.route("/students/load")
def students_load():
    session = get_session()
    csv_file = Path(__file__).parent.parent / "data" / "cast.csv"
    count = load_students_from_csv(session, csv_file)
    return f"Loaded {count} students."

@edit.route("/show/add", methods=["GET", "POST"])
def show_add():
    session = get_session()
    if request.method == "POST":
        title = request.form["title"]
        subtitle = request.form.get("subtitle")
        location = request.form.get("location")
        price = request.form.get("price", type=float)
        dates = request.form.get("dates")  # expected comma-separated YYYY-MM-DD
        dates_list = [d.strip() for d in dates.split(",")] if dates else []
        copyright = request.form.get("copyright")
        notes = request.form.get("notes")
        thanks = request.form.get("thanks")

        cover_img = None
        file = request.files.get("cover_img")
        if file and file.filename:
            filename = secure_filename(file.filename)
            upload_dir = os.path.join(current_app.static_folder, "uploads")
            os.makedirs(upload_dir, exist_ok=True)
            filepath = os.path.join(upload_dir, filename)
            file.save(filepath)
            cover_img = f"uploads/{filename}"

        show = add_show(
            session,
            title,
            subtitle,
            cover_img,
            dates_list,
            location,
            price,
            copyright,
            notes,
            thanks=thanks
        )
        return redirect(url_for("edit.edit_home"))

    return render_template("show_add.jinja")

@edit.route("/role/add/<int:show_id>", methods=["GET", "POST"])
def role_add(show_id):
    session = get_session()
    show = session.get(Show, show_id)
    if not show:
        abort(404)

    existing_role_name = None

    if request.method == "POST":
        name = request.form["name"].strip()
        is_group = bool(request.form.get("is_group"))

        # Check if role already exists
        existing = session.query(Role).filter_by(show_id=show_id, name=name).first()
        if existing:
            existing_role_name = name  # pass to template
        else:
            add_role(session, show_id, name, is_group)
            return redirect(url_for("edit.role_add", show_id=show_id))

    students = session.query(Student).order_by(Student.name).all()
    return render_template(
        "role_add.jinja",
        show=show,
        students=students,
        existing_role_name=existing_role_name
    )

@edit.route("/role/assign", methods=["GET", "POST"])
def role_assign():
    session = get_session()

    if request.method == "POST":
        student_id = int(request.form["student_id"])
        role_id = int(request.form["role_id"])
        order_index = request.form.get("order_index")
        order_index = int(order_index) if order_index else None
        is_group = bool(request.form.get("is_group_member"))
        assign_student_to_role(session, student_id, role_id, order_index, is_group)
        return redirect(url_for("edit.role_assign", show_id=request.form.get("show_id")))

    # GET
    shows = session.query(Show).order_by(Show.title).all()
    students = session.query(Student).order_by(Student.name).all()
    show_id = request.args.get("show_id", type=int)

    # Fetch roles
    if show_id:
        roles = session.query(Role).filter_by(show_id=show_id).order_by(Role.name).all()
    else:
        roles = session.query(Role).order_by(Role.name).all()

    # Only show roles that are unassigned or group roles
    filtered_roles = [r for r in roles if r.is_group or len(r.assignments) == 0]

    # Fetch assignments, **filter by show_id if selected**
    if show_id:
        assignments = session.query(RoleAssignment).join(Role).filter(Role.show_id == show_id).all()
    else:
        assignments = session.query(RoleAssignment).all()

    return render_template(
        "assign_role.jinja",
        shows=shows,
        students=students,
        roles=filtered_roles,
        assignments=assignments,
        selected_show_id=show_id
    )


@edit.route("/crew/add/<int:show_id>", methods=["GET", "POST"])
def crew_add_form(show_id):
    session = get_session()
    show = session.get(Show, show_id)
    if not show:
        abort(404)

    students = session.query(Student).order_by(Student.name).all()
    crew_members = session.query(CrewMember).filter_by(show_id=show_id).order_by(CrewMember.name).all()

    if request.method == "POST":
        student_id = request.form.get("student_id", type=int)
        name = request.form.get("name") or None
        position = request.form.get("position") or None
        
        if student_id:
            student = session.get(Student, student_id)
            name = student.name

        add_crew_member(session, show_id, name, position, student_id)
        return redirect(url_for("edit.crew_add_form", show_id=show_id))

    return render_template(
        "crew_add.jinja",
        show=show,
        students=students,
        crew_members=crew_members
    )

@edit.route("/team/add/<int:show_id>", methods=["GET", "POST"])
def team_add_form(show_id):
    session = get_session()
    show = session.get(Show, show_id)
    if not show:
        abort(404)

    if request.method == "POST":
        name = request.form["name"]
        role = request.form.get("role")
        add_creative_member(session, show_id, name, role)
        return redirect(url_for("edit.team_add_form", show_id=show_id))

    team_members = session.query(CreativeTeamMember).filter_by(show_id=show_id).order_by(CreativeTeamMember.role).all()

    return render_template(
        "team_add.jinja",
        show=show,
        team_members=team_members
    )

@edit.route("/song/add/<int:show_id>", methods=["GET", "POST"])
def song_add(show_id):
    session = get_session()
    show = session.get(Show, show_id)
    if not show:
        abort(404)
    if request.method == "POST":
        title = request.form["title"]
        act_number = request.form.get("act_number", type=int) or 1
        role_ids = request.form.getlist("role_ids")
        role_ids = [int(r) for r in role_ids] if role_ids else []

        add_song(session, show_id, title, act_number, role_ids)

    roles = (
        session.query(Role)
        .filter_by(show_id=show_id)
        .order_by(Role.name)
        .all()
    )

    return render_template(
        "song_add.jinja",
        show=show,
        roles=roles,
    )

@edit.route("/show/info/<int:show_id>", methods=["GET", "POST"])
def show_edit_general(show_id):
    session = get_session()
    show = session.get(Show, show_id)

    if not show:
        abort(404)

    # Handle updating general show info
    if request.method == "POST":
        show.title = request.form.get("title")
        show.subtitle = request.form.get("subtitle")
        show.location = request.form.get("location")
        show.price = request.form.get("price", type=float)
        show.notes = request.form.get("notes")
        show.thanks = request.form.get("thanks")
        show.copyright = request.form.get("copyright")

        # Handle image upload
        file = request.files.get("cover_img")
        if file and file.filename:
            filename = secure_filename(file.filename)
            upload_dir = os.path.join(current_app.static_folder, "uploads")
            os.makedirs(upload_dir, exist_ok=True)
            filepath = os.path.join(upload_dir, filename)
            file.save(filepath)
            show.cover_img = f"uploads/{filename}"

        session.commit()
        return redirect(url_for("edit.show_edit_general", show_id=show.id))

    # Query existing performance dates
    performance_dates = (
        session.query(PerformanceDate)
        .filter_by(show_id=show_id)
        .order_by(PerformanceDate.date)
        .all()
    )

    return render_template(
        "edit_show_general.jinja",
        show=show,
        performance_dates=performance_dates
    )


@edit.route("/show/delete", methods=["POST"])
def show_delete():
    session = get_session()
    show_id = int(request.form["show_id"])
    delete_show(session, show_id)
    return redirect(url_for("edit.edit_home"))

@edit.route("/role/delete/<int:role_id>", methods=["POST"])
def role_delete(role_id):
    session = get_session()
    role = session.get(Role, role_id)
    if not role:
        abort(404)
    show_id = role.show_id
    session.query(RoleAssignment).filter_by(role_id=role_id).delete()
    session.delete(role)
    session.commit()
    return redirect(url_for("edit.role_add", show_id=show_id))

@edit.route("/role/unassign/<int:assignment_id>", methods=["POST"])
def role_unassign(assignment_id):
    session = get_session()
    delete_role_assignment(session, assignment_id)
    return redirect(url_for("edit.role_assign"))

@edit.route("/song/delete/<int:song_id>", methods=["POST"])
def song_delete(song_id):
    session = get_session()
    song = session.get(Song, song_id)

    if not song:
        abort(404)
    
    show_id = song.show_id
    delete_song(session, song_id)
    return redirect(url_for("edit.song_add", show_id=show_id))

@edit.route("/crew/delete/<int:crew_id>", methods=["POST"])
def crew_delete(crew_id):
    session = get_session()
    crew = session.get(CrewMember, crew_id)
    if not crew:
        abort(404)
    show_id = crew.show_id
    delete_crew_member(session, crew_id)
    return redirect(url_for("edit.crew_add_form", show_id=show_id))

@edit.route("/team/delete/<int:member_id>", methods=["POST"])
def team_delete(member_id):
    session = get_session()
    member = session.get(CreativeTeamMember, member_id)
    if not member:
        abort(404)
    show_id = member.show_id
    session.delete(member)
    session.commit()
    return redirect(url_for("edit.team_add_form", show_id=show_id))

@edit.route("/show/date/add/<int:show_id>", methods=["POST"])
def add_performance_date(show_id):
    session = get_session()
    date_str = request.form.get("date")
    if not date_str:
        abort(400, "No date provided")

    # Convert string to Python date object
    date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()

    new_date = PerformanceDate(show_id=show_id, date=date_obj)
    session.add(new_date)
    session.commit()

    return redirect(url_for("edit.show_edit_general", show_id=show_id))

@edit.route("/show/date/<int:date_id>/delete", methods=["POST"])
def delete_performance_date(date_id):
    session = get_session()
    date_obj = session.get(PerformanceDate, date_id)

    if not date_obj:
        abort(404)

    show_id = date_obj.show_id
    session.delete(date_obj)
    session.commit()

    return redirect(url_for("edit.show_edit_general", show_id=show_id))


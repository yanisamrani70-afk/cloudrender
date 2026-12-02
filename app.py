
import os
import hmac
from functools import wraps

import psycopg
from psycopg.rows import dict_row

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from werkzeug.security import (
    check_password_hash,
    generate_password_hash
)


# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "development-secret-key-change-this"
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db():

    database_url = os.environ.get("DATABASE_URL")

    if database_url:

        if database_url.startswith("postgres://"):
            database_url = database_url.replace(
                "postgres://",
                "postgresql://",
                1
            )

        return psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=10
        )

    return psycopg.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("POSTGRES_DB", "university_f5do"),
        user=os.environ.get("POSTGRES_USER", "university_admin"),
        password=os.environ.get("POSTGRES_PASSWORD", ""),
        row_factory=dict_row,
        connect_timeout=10
    )


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def init_db():

    with get_db() as conn:

        with conn.cursor() as cur:

            # Departments table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS departments (
                    id_department SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL UNIQUE,
                    description TEXT
                )
            """)

            # Announcements table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS announcements (
                    id_announcement SERIAL PRIMARY KEY,
                    title VARCHAR(200) NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    department_id INTEGER
                        REFERENCES departments(id_department)
                        ON DELETE SET NULL
                )
            """)

            # Admin table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS admin (
                    id_admin SERIAL PRIMARY KEY,
                    username VARCHAR(50) NOT NULL UNIQUE,
                    password_hash VARCHAR(255) NOT NULL
                )
            """)

            # Default departments
            departments_data = [
                (
                    "Computer Science",
                    "Department of Computer Science and Software Engineering"
                ),
                (
                    "Artificial Intelligence",
                    "Department of Artificial Intelligence and Machine Learning"
                ),
                (
                    "Mathematics",
                    "Department of Mathematics and Statistics"
                ),
                (
                    "Electronics",
                    "Department of Electronics and Telecommunications"
                )
            ]

            cur.executemany(
                """
                INSERT INTO departments (name, description)
                VALUES (%s, %s)
                ON CONFLICT (name) DO NOTHING
                """,
                departments_data
            )

            # Default admin account
            admin_username = os.environ.get("ADMIN_USERNAME", "admin")
            admin_password = os.environ.get("ADMIN_PASSWORD", "admin")

            password_hash = generate_password_hash(admin_password)

            cur.execute(
                """
                INSERT INTO admin (username, password_hash)
                VALUES (%s, %s)
                ON CONFLICT (username) DO NOTHING
                """,
                (admin_username, password_hash)
            )

    print("Database initialized successfully!")


# ==========================================
# LOGIN REQUIRED DECORATOR
# ==========================================

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not session.get("admin"):

            flash("Please log in first.", "warning")

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# ==========================================
# FETCH ANNOUNCEMENTS
# ==========================================

def fetch_announcements(cur, limit=None):

    sql = """
        SELECT
            a.id_announcement AS id,
            a.id_announcement,
            a.title,
            a.content,
            a.created_at,
            a.department_id,
            d.name AS category

        FROM announcements AS a

        LEFT JOIN departments AS d
        ON d.id_department = a.department_id

        ORDER BY
            a.created_at DESC NULLS LAST,
            a.id_announcement DESC
    """

    if limit is not None:

        cur.execute(sql + " LIMIT %s", (limit,))

    else:

        cur.execute(sql)

    return cur.fetchall()


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    with get_db() as conn:

        with conn.cursor() as cur:

            announcements = fetch_announcements(cur, 3)

    return render_template(
        "index.html",
        announcements=announcements
    )


# ==========================================
# DEPARTMENTS
# ==========================================

@app.route("/departments")
def departments():

    with get_db() as conn:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT *
                FROM departments
                ORDER BY id_department
            """)

            departments_data = cur.fetchall()

    return render_template(
        "departments.html",
        departments=departments_data
    )


# ==========================================
# ALL ANNOUNCEMENTS
# ==========================================

@app.route("/announcements")
def announcements():

    with get_db() as conn:

        with conn.cursor() as cur:

            announcements_data = fetch_announcements(cur)

    return render_template(
        "announcements.html",
        announcements=announcements_data
    )


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        with get_db() as conn:

            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT password_hash
                    FROM admin
                    WHERE username = %s
                    """,
                    (username,)
                )

                admin_user = cur.fetchone()

        valid_password = False

        if admin_user:

            stored_password = admin_user["password_hash"]

            try:

                valid_password = check_password_hash(
                    stored_password,
                    password
                )

            except (ValueError, TypeError):

                valid_password = False

            # Support old plain-text admin password
            if not valid_password:

                valid_password = hmac.compare_digest(
                    str(stored_password),
                    password
                )

        if admin_user and valid_password:

            session.clear()

            session["admin"] = True
            session["admin_username"] = username

            flash(
                "Welcome, Administrator!",
                "success"
            )

            return redirect(url_for("admin"))

        flash(
            "Invalid username or password.",
            "danger"
        )

    return render_template("login.html")


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin")
@login_required
def admin():

    with get_db() as conn:

        with conn.cursor() as cur:

            announcements_data = fetch_announcements(cur)

            cur.execute("""
                SELECT *
                FROM departments
                ORDER BY name
            """)

            departments_data = cur.fetchall()

    return render_template(
        "admin.html",
        announcements=announcements_data,
        departments=departments_data
    )


# ==========================================
# ADD ANNOUNCEMENT
# ==========================================

@app.route("/add_announcement", methods=["POST"])
@login_required
def add_announcement():

    title = request.form.get(
        "title", ""
    ).strip()

    content = request.form.get(
        "content", ""
    ).strip()

    department_id = request.form.get(
        "department_id"
    ) or None

    if not title or not content:

        flash(
            "Title and content are required.",
            "danger"
        )

        return redirect(url_for("admin"))

    try:

        department_id = (
            int(department_id)
            if department_id
            else None
        )

    except ValueError:

        flash("Invalid department.", "danger")

        return redirect(url_for("admin"))

    with get_db() as conn:

        with conn.cursor() as cur:

            cur.execute(
                """
                INSERT INTO announcements
                (title, content, department_id)

                VALUES (%s, %s, %s)
                """,
                (title, content, department_id)
            )

    flash(
        "Announcement added successfully!",
        "success"
    )

    return redirect(url_for("admin"))


# ==========================================
# EDIT ANNOUNCEMENT
# ==========================================

@app.route(
    "/edit_announcement/<int:id>",
    methods=["GET", "POST"]
)
@login_required
def edit_announcement(id):

    with get_db() as conn:

        with conn.cursor() as cur:

            if request.method == "POST":

                title = request.form.get(
                    "title", ""
                ).strip()

                content = request.form.get(
                    "content", ""
                ).strip()

                department_id = request.form.get(
                    "department_id"
                ) or None

                if not title or not content:

                    flash(
                        "Title and content are required.",
                        "danger"
                    )

                    return redirect(url_for("admin"))

                try:

                    department_id = (
                        int(department_id)
                        if department_id
                        else None
                    )

                except ValueError:

                    flash(
                        "Invalid department.",
                        "danger"
                    )

                    return redirect(url_for("admin"))

                cur.execute(
                    """
                    UPDATE announcements

                    SET
                        title = %s,
                        content = %s,
                        department_id = %s

                    WHERE id_announcement = %s
                    """,
                    (
                        title,
                        content,
                        department_id,
                        id
                    )
                )

                if cur.rowcount == 0:

                    flash(
                        "Announcement not found.",
                        "danger"
                    )

                else:

                    flash(
                        "Announcement updated successfully!",
                        "success"
                    )

                return redirect(url_for("admin"))

            cur.execute(
                """
                SELECT
                    a.id_announcement AS id,
                    a.*,
                    d.name AS category

                FROM announcements a

                LEFT JOIN departments d
                ON d.id_department = a.department_id

                WHERE a.id_announcement = %s
                """,
                (id,)
            )

            announcement = cur.fetchone()

            cur.execute("""
                SELECT *
                FROM departments
                ORDER BY name
            """)

            departments_data = cur.fetchall()

    if announcement is None:

        flash(
            "Announcement not found.",
            "danger"
        )

        return redirect(url_for("admin"))

    return render_template(
        "edit_announcement.html",
        announcement=announcement,
        departments=departments_data
    )


# ==========================================
# DELETE ANNOUNCEMENT
# ==========================================

@app.route(
    "/delete_announcement/<int:id>",
    methods=["POST"]
)
@login_required
def delete_announcement(id):

    with get_db() as conn:

        with conn.cursor() as cur:

            cur.execute(
                """
                DELETE FROM announcements
                WHERE id_announcement = %s
                """,
                (id,)
            )

    flash(
        "Announcement deleted successfully!",
        "success"
    )

    return redirect(url_for("admin"))


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
@login_required
def logout():

    session.clear()

    flash(
        "You have logged out.",
        "info"
    )

    return redirect(url_for("home"))


# ==========================================
# DATABASE INITIALIZATION
# IMPORTANT: Runs with Gunicorn on Render
# ==========================================

init_db()


# ==========================================
# LOCAL DEVELOPMENT
# ==========================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )

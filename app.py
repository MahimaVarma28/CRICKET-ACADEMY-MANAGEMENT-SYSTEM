import os
import secrets
from contextlib import contextmanager
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from functools import wraps

import mysql.connector
from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for
from mysql.connector import Error as MySQLError
from werkzeug.security import check_password_hash


RESOURCES = {
    "players": {
        "table": "players",
        "id": "player_id",
        "label": "Players",
        "default_on_empty": ("joining_date",),
        "fields": {
            "name": ("Name", "text", True),
            "date_of_birth": ("Date of birth", "date", True),
            "gender": ("Gender", "text", True),
            "phone": ("Phone", "tel", True),
            "email": ("Email", "email", False),
            "address": ("Address", "text", False),
            "joining_date": ("Joining date", "date", False),
            "playing_role": ("Playing role", "text", True),
            "batting_style": ("Batting style", "text", False),
            "bowling_style": ("Bowling style", "text", False),
        },
        "columns": ("player_id", "name", "playing_role", "phone", "email", "joining_date"),
    },
    "coaches": {
        "table": "coaches",
        "id": "coach_id",
        "label": "Coaches",
        "default_on_empty": ("joining_date",),
        "fields": {
            "name": ("Name", "text", True),
            "phone": ("Phone", "tel", True),
            "email": ("Email", "email", False),
            "specialization": ("Specialization", "text", True),
            "experience": ("Experience (years)", "number", True),
            "joining_date": ("Joining date", "date", False),
        },
        "columns": ("coach_id", "name", "specialization", "experience", "phone", "email", "joining_date"),
    },
    "matches": {
        "table": "matches",
        "id": "match_id",
        "label": "Matches",
        "fields": {
            "coach_id": ("Coach ID", "number", False),
            "match_date": ("Match date", "date", True),
            "opponent": ("Opponent", "text", True),
            "venue": ("Venue", "text", True),
            "match_type": ("Match type", "text", True),
            "result": ("Result", "text", True),
            "score": ("Academy score", "text", False),
            "opponent_score": ("Opponent score", "text", False),
        },
        "columns": ("match_id", "match_date", "opponent", "match_type", "result", "venue"),
    },
    "performances": {
        "table": "performances",
        "id": "performance_id",
        "label": "Performance",
        "fields": {
            "player_id": ("Player ID", "number", True),
            "coach_id": ("Coach ID", "number", False),
            "match_id": ("Match ID", "number", True),
            "runs_scored": ("Runs", "number", True),
            "balls_faced": ("Balls faced", "number", True),
            "strike_rate": ("Strike rate", "decimal", True),
            "sixes": ("Sixes", "number", True),
            "fours": ("Fours", "number", True),
            "overs_bowled": ("Overs bowled", "decimal", True),
            "wickets": ("Wickets", "number", True),
            "maidens": ("Maidens", "number", True),
        },
        "columns": ("performance_id", "player_id", "match_id", "runs_scored", "wickets", "strike_rate"),
    },
    "training": {
        "table": "training_schedules",
        "id": "training_id",
        "label": "Training",
        "fields": {
            "coach_id": ("Coach ID", "number", True),
            "training_day": ("Training date", "date", True),
            "strtime": ("Start time", "time", True),
            "end_time": ("End time", "time", True),
            "training_type": ("Training type", "text", True),
            "venue": ("Venue", "text", True),
            "description": ("Description", "text", False),
        },
        "columns": ("training_id", "training_day", "strtime", "end_time", "training_type", "venue"),
    },
    "payments": {
        "table": "payments",
        "id": "payment_id",
        "label": "Payments",
        "default_on_empty": ("payment_date",),
        "fields": {
            "player_id": ("Player ID", "number", True),
            "payment_date": ("Payment date", "datetime-local", False),
            "amount": ("Amount", "decimal", True),
            "payment_type": ("Payment type", "text", True),
            "payment_method": ("Payment method", "text", True),
            "transaction_id": ("Transaction ID", "text", False),
            "payment_status": ("Status", "text", True),
        },
        "columns": ("payment_id", "player_id", "payment_date", "amount", "payment_type", "payment_status"),
    },
    "feedback": {
        "table": "feedback",
        "id": "feedback_id",
        "label": "Feedback",
        "default_on_empty": ("feedback_date",),
        "fields": {
            "player_id": ("Player ID", "number", True),
            "feedback_date": ("Feedback date", "datetime-local", False),
            "rating": ("Rating (1–5)", "number", True),
            "comments": ("Comments", "textarea", False),
        },
        "columns": ("feedback_id", "player_id", "feedback_date", "rating", "comments"),
    },
}
OPTION_RESOURCES = {
    "players": ("players", "player_id", "name"),
    "coaches": ("coaches", "coach_id", "name"),
    "matches": ("matches", "match_id", "opponent"),
}
OPTION_FIELDS = {
    "player_id": "players",
    "coach_id": "coaches",
    "match_id": "matches",
}


def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "false").lower() == "true",
    )

    @contextmanager
    def database_cursor():
        connection = mysql.connector.connect(
            host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
            port=int(os.environ.get("MYSQL_PORT", "3306")),
            user=os.environ.get("MYSQL_USER", "cricket_app"),
            password=os.environ.get("MYSQL_PASSWORD", ""),
            database=os.environ.get("MYSQL_DATABASE", "cricket_academy"),
        )
        cursor = connection.cursor(dictionary=True)
        try:
            yield connection, cursor
        finally:
            cursor.close()
            connection.close()

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != "admin":
                if request.path.startswith("/api/"):
                    return jsonify(error="Please sign in as an administrator."), 401
                return redirect(url_for("login_page"))
            return view(*args, **kwargs)

        return wrapped

    def csrf_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            token = request.headers.get("X-CSRF-Token")
            expected = session.get("csrf_token")
            if not token or not expected or not secrets.compare_digest(token, expected):
                return jsonify(error="Your session expired. Refresh and try again."), 403
            return view(*args, **kwargs)

        return wrapped

    def db_error(error):
        errno = getattr(error, "errno", None)
        if errno in (1062, 1451, 1452, 3819):
            app.logger.info("Rejected database constraint: %s", error)
            if errno == 1062:
                return jsonify(error="A record with that unique value already exists."), 409
            if errno == 1451:
                return jsonify(error="This record is still used by related records."), 409
            return jsonify(error="Check the related IDs and field values, then try again."), 400
        if errno == 1406:
            return jsonify(error="One or more values are longer than the allowed limit."), 400
        app.logger.exception("Database request failed: %s", error)
        return jsonify(error="The database request could not be completed."), 503

    def json_value(value):
        if isinstance(value, (date, datetime, time)):
            return value.isoformat()
        if isinstance(value, Decimal):
            return float(value)
        return value

    def serialize(rows):
        return [{key: json_value(value) for key, value in row.items()} for row in rows]

    def validate_payload(resource, payload, partial=False):
        fields = resource["fields"]
        if not isinstance(payload, dict):
            return None, "Send a JSON object."
        unknown = set(payload) - set(fields)
        if unknown:
            return None, "Unknown field: " + ", ".join(sorted(unknown))
        if not partial:
            missing = [
                key for key, (_, _, required) in fields.items()
                if required and (key not in payload or payload[key] in ("", None))
            ]
            if missing:
                return None, "Required fields: " + ", ".join(missing)
        values = {}
        for key, raw in payload.items():
            if raw in ("", None):
                if key in resource.get("default_on_empty", ()):
                    continue
                values[key] = None
                continue
            label, field_type, _ = fields[key]
            try:
                if field_type == "number":
                    if isinstance(raw, bool) or not isinstance(raw, (str, int)):
                        raise ValueError
                    values[key] = int(raw)
                elif field_type == "decimal":
                    values[key] = Decimal(str(raw))
                    if not values[key].is_finite():
                        raise InvalidOperation
                elif field_type == "date":
                    values[key] = date.fromisoformat(raw)
                elif field_type == "time":
                    values[key] = time.fromisoformat(raw)
                elif field_type == "datetime-local":
                    values[key] = datetime.fromisoformat(raw)
                elif not isinstance(raw, str):
                    return None, f"{label} must be text."
                else:
                    values[key] = raw
            except (TypeError, ValueError, InvalidOperation):
                return None, f"{label} has an invalid value."
        return values, None

    @app.get("/login")
    def login_page():
        if session.get("role") == "admin":
            return redirect(url_for("home"))
        return render_template("login.html")

    @app.get("/")
    @admin_required
    def home():
        session.setdefault("csrf_token", secrets.token_urlsafe(32))
        return render_template("dashboard.html", csrf_token=session["csrf_token"])

    @app.post("/api/login")
    def login():
        payload = request.get_json(silent=True) or {}
        if not isinstance(payload, dict):
            return jsonify(error="Enter your email and password."), 400
        email = payload.get("email", "")
        password = payload.get("password", "")
        if not isinstance(email, str) or not isinstance(password, str):
            return jsonify(error="Enter your email and password."), 400
        email = email.strip().lower()
        if not email or not password:
            return jsonify(error="Enter your email and password."), 400
        try:
            with database_cursor() as (_, cursor):
                cursor.execute(
                    "SELECT user_id, email, password_hash, role FROM users WHERE email = %s",
                    (email,),
                )
                user = cursor.fetchone()
        except MySQLError as error:
            return db_error(error)
        if not user or user["role"] != "admin" or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify(error="The email or password is incorrect."), 401
        session.clear()
        session["user_id"] = user["user_id"]
        session["email"] = user["email"]
        session["role"] = user["role"]
        session["csrf_token"] = secrets.token_urlsafe(32)
        return jsonify(ok=True)

    @app.post("/api/logout")
    @admin_required
    @csrf_required
    def logout():
        session.clear()
        return jsonify(ok=True)

    @app.get("/api/summary")
    @admin_required
    def summary():
        try:
            with database_cursor() as (_, cursor):
                counts = {}
                for resource, config in RESOURCES.items():
                    cursor.execute(f"SELECT COUNT(*) AS count FROM `{config['table']}`")
                    counts[resource] = cursor.fetchone()["count"]
                cursor.execute(
                    "SELECT COUNT(*) AS count FROM training_schedules "
                    "WHERE training_day >= CURRENT_DATE"
                )
                counts["training"] = cursor.fetchone()["count"]
                cursor.execute(
                    "SELECT COALESCE(SUM(amount), 0) AS total FROM payments "
                    "WHERE payment_status = 'Paid'"
                )
                counts["revenue"] = json_value(cursor.fetchone()["total"])
                cursor.execute(
                    "SELECT training_id, training_day, strtime, end_time, training_type, venue "
                    "FROM training_schedules WHERE training_day >= CURRENT_DATE "
                    "ORDER BY training_day, strtime LIMIT 5"
                )
                upcoming = serialize(cursor.fetchall())
        except MySQLError as error:
            return db_error(error)
        return jsonify(counts=counts, upcoming=upcoming)

    @app.get("/api/<resource_name>")
    @admin_required
    def list_records(resource_name):
        config = RESOURCES.get(resource_name)
        if not config:
            abort(404)
        columns = ", ".join(
            f"`{column}`" for column in (config["id"], *config["fields"].keys())
        )
        try:
            with database_cursor() as (_, cursor):
                cursor.execute(
                    f"SELECT {columns} FROM `{config['table']}` "
                    f"ORDER BY `{config['id']}` DESC LIMIT 500"
                )
                rows = serialize(cursor.fetchall())
        except MySQLError as error:
            return db_error(error)
        return jsonify(rows=rows, fields=[
            {
                "key": key,
                "label": definition[0],
                "type": definition[1],
                "required": definition[2],
                "options_resource": OPTION_FIELDS.get(key),
            }
            for key, definition in config["fields"].items()
        ])

    @app.get("/api/options/<resource_name>")
    @admin_required
    def list_options(resource_name):
        source = OPTION_RESOURCES.get(resource_name)
        if not source:
            abort(404)
        table, id_column, label_column = source
        try:
            with database_cursor() as (_, cursor):
                cursor.execute(
                    f"SELECT `{id_column}`, `{label_column}` FROM `{table}` "
                    f"ORDER BY `{label_column}` LIMIT 1000"
                )
                rows = cursor.fetchall()
        except MySQLError as error:
            return db_error(error)
        return jsonify(rows=[
            {"id": row[id_column], "label": row[label_column]} for row in rows
        ])

    @app.post("/api/<resource_name>")
    @admin_required
    @csrf_required
    def create_record(resource_name):
        config = RESOURCES.get(resource_name)
        if not config:
            abort(404)
        values, error = validate_payload(config, request.get_json(silent=True))
        if error:
            return jsonify(error=error), 400
        columns = ", ".join(f"`{column}`" for column in values)
        placeholders = ", ".join(["%s"] * len(values))
        try:
            with database_cursor() as (connection, cursor):
                cursor.execute(
                    f"INSERT INTO `{config['table']}` ({columns}) VALUES ({placeholders})",
                    tuple(values.values()),
                )
                connection.commit()
        except MySQLError as error:
            return db_error(error)
        return jsonify(ok=True), 201

    @app.route("/api/<resource_name>/<int:record_id>", methods=["PUT", "DELETE"])
    @admin_required
    @csrf_required
    def update_or_delete_record(resource_name, record_id):
        config = RESOURCES.get(resource_name)
        if not config:
            abort(404)
        try:
            with database_cursor() as (connection, cursor):
                if request.method == "DELETE":
                    cursor.execute(
                        f"DELETE FROM `{config['table']}` WHERE `{config['id']}` = %s",
                        (record_id,),
                    )
                    if cursor.rowcount == 0:
                        return jsonify(error="Record not found."), 404
                else:
                    values, error = validate_payload(
                        config, request.get_json(silent=True), partial=True
                    )
                    if error:
                        return jsonify(error=error), 400
                    if not values:
                        return jsonify(error="Provide at least one field to update."), 400
                    assignments = ", ".join(f"`{key}` = %s" for key in values)
                    cursor.execute(
                        f"UPDATE `{config['table']}` SET {assignments} "
                        f"WHERE `{config['id']}` = %s",
                        (*values.values(), record_id),
                    )
                    if cursor.rowcount == 0:
                        cursor.execute(
                            f"SELECT 1 FROM `{config['table']}` WHERE `{config['id']}` = %s",
                            (record_id,),
                        )
                        if not cursor.fetchone():
                            return jsonify(error="Record not found."), 404
                connection.commit()
        except MySQLError as error:
            return db_error(error)
        return jsonify(ok=True)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)

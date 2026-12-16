# Cricket Academy Management System

A Python and MySQL management portal for academy administrators. The interface uses plain HTML, CSS, and JavaScript. It manages players, coaches, training schedules, matches, performance records, payments, and feedback.

## Requirements

- Python 3.10+
- MySQL 8.0+

## Setup

1. Create a MySQL database and tables:

   ```sh
   mysql -u root -p < schema.sql
   ```

2. Create an application user with access to the database:

   ```sql
   CREATE USER 'cricket_app'@'127.0.0.1' IDENTIFIED BY 'your-database-password';
   GRANT SELECT, INSERT, UPDATE, DELETE ON cricket_academy.* TO 'cricket_app'@'127.0.0.1';
   ```

   Then export the connection settings and a strong Flask secret:

   ```sh
   export MYSQL_HOST=127.0.0.1
   export MYSQL_PORT=3306
   export MYSQL_USER=cricket_app
   export MYSQL_PASSWORD='your-database-password'
   export MYSQL_DATABASE=cricket_academy
   export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
   ```

3. Install dependencies, create the first administrator, and run the development server:

   ```sh
   python -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   python create_admin.py
   python app.py
   ```

4. Open <http://127.0.0.1:5000> and sign in with the administrator account you created.

The app reads secrets and database credentials from environment variables; it does not include default login credentials. Set `COOKIE_SECURE=true` when serving over HTTPS. The Flask development server is intended for local development; use a production WSGI server and HTTPS for deployment.

## Data and access

`schema.sql` creates the tables represented by the repository's data dictionary, plus a separate `users` table for password hashes and administrator accounts. Player and coach records do not store plaintext passwords. Use `create_admin.py` to add an administrator.

The administrator portal supports adding, editing, listing, searching, and deleting records. Foreign-key values such as player, coach, and match IDs can be found in their respective sections. MySQL enforces references between related records and may reject deletion while dependent records exist.

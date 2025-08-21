# backend.py

import psycopg2
from datetime import datetime, timedelta

# Database connection details
DB_HOST = "localhost"
DB_NAME = "fitness tracker"
DB_USER = "postgres"
DB_PASS = "30213"

def get_db_connection():
    """Establishes and returns a database connection."""
    conn = None
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASS
        )
        return conn
    except psycopg2.OperationalError as e:
        print(f"Error connecting to the database: {e}")
        return None

# --- User Profile CRUD Operations ---

def create_user(name, email, weight):
    """Inserts a new user into the database."""
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (name, email, weight_kg) VALUES (%s, %s, %s) RETURNING user_id;",
            (name, email, weight)
        )
        user_id = cur.fetchone()[0]
        conn.commit()
        return user_id
    except psycopg2.IntegrityError:
        return "Email already exists."
    except Exception as e:
        conn.rollback()
        return str(e)
    finally:
        if conn: conn.close()

def read_user(user_id):
    """Retrieves user details by ID."""
    conn = get_db_connection()
    if not conn: return None
    try:
        cur = conn.cursor()
        cur.execute("SELECT user_id, name, email, weight_kg FROM users WHERE user_id = %s;", (user_id,))
        user = cur.fetchone()
        return user
    except Exception as e:
        print(f"Error reading user: {e}")
        return None
    finally:
        if conn: conn.close()

def update_user(user_id, name=None, email=None, weight=None):
    """Updates a user's profile."""
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        query = "UPDATE users SET "
        params = []
        if name is not None:
            query += "name = %s, "
            params.append(name)
        if email is not None:
            query += "email = %s, "
            params.append(email)
        if weight is not None:
            query += "weight_kg = %s, "
            params.append(weight)
        
        query = query.rstrip(", ") + " WHERE user_id = %s;"
        params.append(user_id)
        
        cur.execute(query, tuple(params))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error updating user: {e}")
        return False
    finally:
        if conn: conn.close()

def delete_user(user_id):
    """Deletes a user and all related data."""
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM exercises WHERE workout_id IN (SELECT workout_id FROM workouts WHERE user_id = %s);", (user_id,))
        cur.execute("DELETE FROM workouts WHERE user_id = %s;", (user_id,))
        cur.execute("DELETE FROM friends WHERE user_id = %s OR friend_id = %s;", (user_id, user_id))
        cur.execute("DELETE FROM goals WHERE user_id = %s;", (user_id,))
        cur.execute("DELETE FROM users WHERE user_id = %s;", (user_id,))
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error deleting user: {e}")
        return False
    finally:
        if conn: conn.close()

# --- Workout and Exercise CRUD Operations ---

def create_workout(user_id, workout_date, duration):
    """Inserts a new workout record."""
    conn = get_db_connection()
    if not conn: return None
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO workouts (user_id, workout_date, duration_minutes) VALUES (%s, %s, %s) RETURNING workout_id;",
            (user_id, workout_date, duration)
        )
        workout_id = cur.fetchone()[0]
        conn.commit()
        return workout_id
    except Exception as e:
        conn.rollback()
        print(f"Error creating workout: {e}")
        return None
    finally:
        if conn: conn.close()

def add_exercise_to_workout(workout_id, name, reps, sets, weight):
    """Adds an exercise to a specific workout."""
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO exercises (workout_id, exercise_name, reps, sets, weight_lifted_kg) VALUES (%s, %s, %s, %s, %s);",
            (workout_id, name, reps, sets, weight)
        )
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error adding exercise: {e}")
        return False
    finally:
        if conn: conn.close()

def get_user_workouts(user_id):
    """Retrieves all workouts for a given user."""
    conn = get_db_connection()
    if not conn: return []
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT workout_id, workout_date, duration_minutes FROM workouts WHERE user_id = %s ORDER BY workout_date DESC;",
            (user_id,)
        )
        workouts = cur.fetchall()
        
        workouts_with_exercises = []
        for workout in workouts:
            workout_id, date, duration = workout
            cur.execute(
                "SELECT exercise_name, reps, sets, weight_lifted_kg FROM exercises WHERE workout_id = %s;",
                (workout_id,)
            )
            exercises = cur.fetchall()
            workouts_with_exercises.append({
                "workout_id": workout_id,
                "date": date,
                "duration": duration,
                "exercises": exercises
            })
        return workouts_with_exercises
    except Exception as e:
        print(f"Error getting user workouts: {e}")
        return []
    finally:
        if conn: conn.close()

# --- Friends & Leaderboard CRUD Operations ---

def add_friend(user_id, friend_email):
    """Adds a new friend connection."""
    conn = get_db_connection()
    if not conn: return "Database connection failed."
    try:
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM users WHERE email = %s;", (friend_email,))
        friend_id = cur.fetchone()
        
        if not friend_id:
            return "Friend's email not found."
        
        friend_id = friend_id[0]
        
        if user_id == friend_id:
            return "You cannot add yourself as a friend."
            
        cur.execute(
            "INSERT INTO friends (user_id, friend_id) VALUES (%s, %s), (%s, %s) ON CONFLICT (user_id, friend_id) DO NOTHING;",
            (user_id, friend_id, friend_id, user_id)
        )
        conn.commit()
        return "Friend added successfully."
    except Exception as e:
        conn.rollback()
        return f"Error adding friend: {e}"
    finally:
        if conn: conn.close()

def remove_friend(user_id, friend_id):
    """Removes a friend connection."""
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute(
            "DELETE FROM friends WHERE (user_id = %s AND friend_id = %s) OR (user_id = %s AND friend_id = %s);",
            (user_id, friend_id, friend_id, user_id)
        )
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error removing friend: {e}")
        return False
    finally:
        if conn: conn.close()

def get_friends(user_id):
    """Retrieves a list of all friends for a user."""
    conn = get_db_connection()
    if not conn: return []
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT u.user_id, u.name FROM users u JOIN friends f ON u.user_id = f.friend_id WHERE f.user_id = %s;",
            (user_id,)
        )
        return cur.fetchall()
    except Exception as e:
        print(f"Error getting friends: {e}")
        return []
    finally:
        if conn: conn.close()

def get_leaderboard_by_duration(user_id):
    """Generates a leaderboard based on total workout minutes for the current week."""
    conn = get_db_connection()
    if not conn: return []
    try:
        cur = conn.cursor()
        
        # Get the start of the current week (Sunday)
        today = datetime.now().date()
        start_of_week = today - timedelta(days=today.weekday())
        
        cur.execute(
            """
            SELECT u.name, SUM(w.duration_minutes) AS total_duration
            FROM users u
            JOIN friends f ON u.user_id = f.friend_id OR u.user_id = %s
            JOIN workouts w ON u.user_id = w.user_id
            WHERE f.user_id = %s AND w.workout_date >= %s
            GROUP BY u.name
            ORDER BY total_duration DESC;
            """,
            (user_id, user_id, start_of_week)
        )
        leaderboard = cur.fetchall()
        return leaderboard
    except Exception as e:
        print(f"Error getting leaderboard: {e}")
        return []
    finally:
        if conn: conn.close()

# --- Goal Setting CRUD Operations ---

def create_goal(user_id, goal_description):
    """Adds a new goal for the user."""
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO goals (user_id, goal_description) VALUES (%s, %s);",
            (user_id, goal_description)
        )
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error setting goal: {e}")
        return False
    finally:
        if conn: conn.close()

def get_user_goals(user_id):
    """Retrieves all goals for a user."""
    conn = get_db_connection()
    if not conn: return []
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT goal_id, goal_description, is_completed FROM goals WHERE user_id = %s;",
            (user_id,)
        )
        return cur.fetchall()
    except Exception as e:
        print(f"Error getting goals: {e}")
        return []
    finally:
        if conn: conn.close()

def update_goal_status(goal_id, is_completed):
    """Updates the completion status of a goal."""
    conn = get_db_connection()
    if not conn: return False
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE goals SET is_completed = %s WHERE goal_id = %s;",
            (is_completed, goal_id)
        )
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error updating goal status: {e}")
        return False
    finally:
        if conn: conn.close()

# --- Business Insights Functions ---

def get_user_insights(user_id):
    """
    Retrieves key fitness insights for a user.
    Uses COUNT, SUM, AVG, MIN, MAX.
    """
    conn = get_db_connection()
    if not conn: return {}
    try:
        cur = conn.cursor()
        
        # Total workouts
        cur.execute("SELECT COUNT(*) FROM workouts WHERE user_id = %s;", (user_id,))
        total_workouts = cur.fetchone()[0]
        
        # Total duration
        cur.execute("SELECT SUM(duration_minutes) FROM workouts WHERE user_id = %s;", (user_id,))
        total_duration = cur.fetchone()[0] or 0
        
        # Average duration
        cur.execute("SELECT AVG(duration_minutes) FROM workouts WHERE user_id = %s;", (user_id,))
        avg_duration = cur.fetchone()[0] or 0
        
        # Max weight lifted for each exercise
        cur.execute("""
            SELECT exercise_name, MAX(weight_lifted_kg) 
            FROM exercises e JOIN workouts w ON e.workout_id = w.workout_id
            WHERE w.user_id = %s
            GROUP BY exercise_name;
        """, (user_id,))
        max_weights = cur.fetchall()

        # Min and Max workout dates
        cur.execute("SELECT MIN(workout_date), MAX(workout_date) FROM workouts WHERE user_id = %s;", (user_id,))
        min_max_dates = cur.fetchone()

        return {
            "total_workouts": total_workouts,
            "total_duration": total_duration,
            "avg_duration": avg_duration,
            "max_weights_per_exercise": max_weights,
            "first_workout_date": min_max_dates[0],
            "last_workout_date": min_max_dates[1]
        }
    except Exception as e:
        print(f"Error retrieving insights: {e}")
        return {}
    finally:
        if conn: conn.close()
-- Table to store user profile information
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    weight_kg NUMERIC(5, 2)
);

-- Table to manage social connections (friends)
CREATE TABLE IF NOT EXISTS friends (
    user_id INTEGER REFERENCES users(user_id),
    friend_id INTEGER REFERENCES users(user_id),
    PRIMARY KEY (user_id, friend_id),
    CONSTRAINT different_users CHECK (user_id != friend_id)
);

-- Table to log workouts
CREATE TABLE IF NOT EXISTS workouts (
    workout_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    workout_date DATE NOT NULL,
    duration_minutes INTEGER NOT NULL
);

-- Table to detail exercises within each workout
CREATE TABLE IF NOT EXISTS exercises (
    exercise_id SERIAL PRIMARY KEY,
    workout_id INTEGER REFERENCES workouts(workout_id),
    exercise_name VARCHAR(255) NOT NULL,
    reps INTEGER,
    sets INTEGER,
    weight_lifted_kg NUMERIC(7, 2)
);

-- Table to set and track personal fitness goals
CREATE TABLE IF NOT EXISTS goals (
    goal_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    goal_description TEXT NOT NULL,
    is_completed BOOLEAN DEFAULT FALSE
);
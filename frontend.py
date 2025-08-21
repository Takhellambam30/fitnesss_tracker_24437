# frontend.py

import streamlit as st
import pandas as pd
from backend import *

# Set page configuration
st.set_page_config(
    page_title="💪 Fitness Tracker",
    page_icon="🏋️",
    layout="wide"
)

# Initialize session state for user authentication
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.user_name = None

# --- Main App Logic ---

def show_main_app():
    """Renders the main fitness tracking application."""
    st.sidebar.title(f"Hello, {st.session_state.user_name}! 👋")
    page = st.sidebar.selectbox(
        "Navigation",
        ["Dashboard", "Log Workout", "My Workouts", "Friends & Leaderboard", "Goals", "Business Insights"]
    )
    
    st.sidebar.button("Logout", on_click=logout)

    if page == "Dashboard":
        show_dashboard()
    elif page == "Log Workout":
        show_log_workout()
    elif page == "My Workouts":
        show_my_workouts()
    elif page == "Friends & Leaderboard":
        show_friends_leaderboard()
    elif page == "Goals":
        show_goals()
    elif page == "Business Insights":
        show_business_insights()

def show_dashboard():
    """Displays the user's main dashboard."""
    st.title("Dashboard")
    
    user_info = read_user(st.session_state.user_id)
    if user_info:
        st.subheader("Your Profile")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Name", user_info[1])
        with col2:
            st.metric("Email", user_info[2])
        with col3:
            st.metric("Weight", f"{user_info[3]} kg")
    
    st.subheader("Recent Workouts")
    workouts = get_user_workouts(st.session_state.user_id)
    if workouts:
        df = pd.DataFrame(workouts)
        df['date'] = df['date'].dt.strftime('%Y-%m-%d')
        st.table(df[['date', 'duration', 'exercises']].head(5))
    else:
        st.info("You haven't logged any workouts yet. Go to 'Log Workout' to get started!")

    st.subheader("Current Goals")
    goals = get_user_goals(st.session_state.user_id)
    if goals:
        df_goals = pd.DataFrame(goals, columns=['Goal ID', 'Description', 'Completed'])
        st.table(df_goals[['Description', 'Completed']])
    else:
        st.info("No goals set. Go to 'Goals' to create one.")

def show_log_workout():
    """Allows the user to log a new workout with exercises."""
    st.title("Log a New Workout")

    with st.form("new_workout_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            workout_date = st.date_input("Date")
        with col2:
            duration = st.number_input("Duration (minutes)", min_value=1)
        
        st.subheader("Exercises")
        num_exercises = st.number_input("Number of exercises", min_value=1, max_value=10, value=1)
        
        exercises = []
        for i in range(num_exercises):
            st.markdown(f"**Exercise {i+1}**")
            exercise_name = st.text_input("Exercise Name", key=f"ex_name_{i}")
            reps = st.number_input("Reps", min_value=1, key=f"reps_{i}")
            sets = st.number_input("Sets", min_value=1, key=f"sets_{i}")
            weight = st.number_input("Weight Lifted (kg)", min_value=0.0, key=f"weight_{i}")
            exercises.append((exercise_name, reps, sets, weight))

        submit_button = st.form_submit_button("Log Workout")

        if submit_button:
            workout_id = create_workout(st.session_state.user_id, workout_date, duration)
            if workout_id:
                for exercise in exercises:
                    add_exercise_to_workout(workout_id, *exercise)
                st.success("Workout logged successfully!")
            else:
                st.error("Failed to log workout.")
                
def show_my_workouts():
    """Displays the user's workout history with details."""
    st.title("My Workout History")
    
    workouts = get_user_workouts(st.session_state.user_id)
    
    if workouts:
        for workout in workouts:
            st.subheader(f"Workout on {workout['date'].strftime('%Y-%m-%d')}")
            st.write(f"**Duration:** {workout['duration']} minutes")
            
            st.markdown("### Exercises Performed")
            if workout['exercises']:
                df_exercises = pd.DataFrame(
                    workout['exercises'],
                    columns=['Exercise', 'Reps', 'Sets', 'Weight (kg)']
                )
                st.table(df_exercises)
            else:
                st.info("No exercises logged for this workout.")
            
            st.markdown("---")
    else:
        st.info("You have no workouts logged yet.")

def show_friends_leaderboard():
    """Manages friends and displays the leaderboard."""
    st.title("Friends & Leaderboard")

    st.subheader("Add a Friend")
    with st.form("add_friend_form", clear_on_submit=True):
        friend_email = st.text_input("Friend's Email")
        submit_add = st.form_submit_button("Add Friend")
        if submit_add and friend_email:
            result = add_friend(st.session_state.user_id, friend_email)
            if result == "Friend added successfully.":
                st.success(result)
            else:
                st.error(result)

    st.subheader("My Friends")
    friends = get_friends(st.session_state.user_id)
    if friends:
        df_friends = pd.DataFrame(friends, columns=['ID', 'Name'])
        st.table(df_friends)
        
        friend_to_remove = st.selectbox("Select a friend to remove", options=[f[0] for f in friends], format_func=lambda x: [f[1] for f in friends if f[0] == x][0] )
        if st.button("Remove Selected Friend"):
            if remove_friend(st.session_state.user_id, friend_to_remove):
                st.success("Friend removed.")
                st.experimental_rerun()
            else:
                st.error("Failed to remove friend.")
    else:
        st.info("You have no friends on the app.")

    st.subheader("Weekly Workout Leaderboard")
    leaderboard_data = get_leaderboard_by_duration(st.session_state.user_id)
    if leaderboard_data:
        df_leaderboard = pd.DataFrame(leaderboard_data, columns=['Name', 'Total Duration (minutes)'])
        df_leaderboard['Rank'] = df_leaderboard['Total Duration (minutes)'].rank(method='dense', ascending=False)
        st.table(df_leaderboard[['Rank', 'Name', 'Total Duration (minutes)']].sort_values(by='Rank'))
    else:
        st.info("No leaderboard data available for the current week.")

def show_goals():
    """Allows the user to set and track fitness goals."""
    st.title("Fitness Goals")
    
    st.subheader("Set a New Goal")
    with st.form("new_goal_form", clear_on_submit=True):
        goal_description = st.text_area("Goal Description (e.g., 'Workout 5 times a week')")
        submit_goal = st.form_submit_button("Add Goal")
        if submit_goal and goal_description:
            if create_goal(st.session_state.user_id, goal_description):
                st.success("Goal added successfully!")
                st.experimental_rerun()
            else:
                st.error("Failed to add goal.")

    st.subheader("My Goals")
    goals = get_user_goals(st.session_state.user_id)
    if goals:
        for goal in goals:
            goal_id, description, completed = goal
            st.checkbox(description, value=completed, key=f"goal_{goal_id}", on_change=update_goal_status_callback, args=(goal_id,))
    else:
        st.info("No goals set yet.")
        
def update_goal_status_callback(goal_id):
    """Callback function to update a goal's status."""
    is_completed = st.session_state[f"goal_{goal_id}"]
    update_goal_status(goal_id, is_completed)
    st.success("Goal status updated!")

def show_business_insights():
    """Displays key insights using aggregate functions."""
    st.title("Business Insights")
    
    insights = get_user_insights(st.session_state.user_id)
    
    if insights["total_workouts"] > 0:
        st.subheader("Overall Workout Summary")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Workouts", insights["total_workouts"])
        with col2:
            st.metric("Total Duration", f"{insights['total_duration']} minutes")
        with col3:
            st.metric("Avg. Duration per Workout", f"{insights['avg_duration']:.2f} minutes")
        
        st.subheader("Weight Progress")
        if insights["max_weights_per_exercise"]:
            df_max_weights = pd.DataFrame(
                insights["max_weights_per_exercise"],
                columns=['Exercise', 'Max Weight (kg)']
            )
            st.bar_chart(df_max_weights.set_index('Exercise'))
        else:
            st.info("No weightlifting data to display.")

        st.subheader("First and Last Workout Dates")
        if insights["first_workout_date"] and insights["last_workout_date"]:
            st.write(f"Your fitness journey began on **{insights['first_workout_date'].strftime('%Y-%m-%d')}** and your most recent workout was on **{insights['last_workout_date'].strftime('%Y-%m-%d')}**.")

    else:
        st.info("Log some workouts to see your insights here!")

# --- Login/Signup Logic ---

def login():
    """Handles user login."""
    st.title("Welcome to the Fitness Tracker!")
    st.subheader("Login")
    with st.form("login_form"):
        email = st.text_input("Email")
        submit = st.form_submit_button("Login")
        if submit and email:
            conn = get_db_connection()
            if not conn:
                st.error("Database connection failed.")
                return
            try:
                cur = conn.cursor()
                cur.execute("SELECT user_id, name FROM users WHERE email = %s;", (email,))
                user = cur.fetchone()
                if user:
                    st.session_state.logged_in = True
                    st.session_state.user_id = user[0]
                    st.session_state.user_name = user[1]
                    st.success(f"Welcome back, {user[1]}!")
                    st.experimental_rerun()
                else:
                    st.error("User not found. Please sign up.")
            finally:
                if conn: conn.close()

def signup():
    """Handles user signup."""
    st.title("Welcome to the Fitness Tracker!")
    st.subheader("Sign Up")
    with st.form("signup_form"):
        name = st.text_input("Name")
        email = st.text_input("Email")
        weight = st.number_input("Weight (kg)", min_value=1.0)
        submit = st.form_submit_button("Sign Up")
        
        if submit and name and email and weight:
            result = create_user(name, email, weight)
            if isinstance(result, int):
                st.session_state.logged_in = True
                st.session_state.user_id = result
                st.session_state.user_name = name
                st.success(f"Account created successfully for {name}!")
                st.info("You are now logged in. Rerunning app...")
                st.experimental_rerun()
            else:
                st.error(f"Sign up failed: {result}")

def logout():
    """Logs out the user and clears session state."""
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.info("You have been logged out.")
    st.experimental_rerun()

# --- Entry Point ---

if __name__ == "__main__":
    if st.session_state.logged_in:
        show_main_app()
    else:
        st.sidebar.title("Login / Sign Up")
        choice = st.sidebar.radio("Go to", ["Login", "Sign Up"])
        if choice == "Login":
            login()
        else:
            signup()
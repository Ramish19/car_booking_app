"""
Main Flask Application File
This is the main file that runs the car booking web application.
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

# Create Flask application instance
app = Flask(__name__)

# Secret key for sessions (needed for flash messages and login sessions)
app.secret_key = 'car_booking_secret_key_123'

# Static admin credentials (for academic purposes only)
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin123"


# Initialize database
def init_db():
    """
    Create database tables if they don't exist.
    This function runs when the app starts.
    """
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    # Create cars table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT NOT NULL
        )
    ''')

    # Create drivers table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS drivers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    # Create bookings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            car_id INTEGER NOT NULL,
            user_name TEXT NOT NULL,
            pickup_location TEXT NOT NULL,
            destination TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            driver_id INTEGER,
            payment_status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (car_id) REFERENCES cars (id),
            FOREIGN KEY (driver_id) REFERENCES drivers (id)
        )
    ''')

    # Insert sample cars if table is empty
    cursor.execute('SELECT COUNT(*) FROM cars')
    if cursor.fetchone()[0] == 0:
        sample_cars = [
            ("Toyota Camry", "Comfortable sedan with great fuel efficiency. Perfect for city rides."),
            ("Honda Civic", "Reliable compact car with modern features. Excellent for daily commute."),
            ("Ford Explorer", "Spacious SUV with 7 seats. Ideal for family trips."),
            ("Tesla Model 3", "Electric car with autopilot. Eco-friendly and high-tech."),
            ("Mercedes-Benz C-Class", "Luxury sedan with premium features. For special occasions.")
        ]
        cursor.executemany(
            'INSERT INTO cars (name, description) VALUES (?, ?)',
            sample_cars
        )

    conn.commit()
    conn.close()


# Run database initialization
init_db()


# Helper function to get database connection
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


# Home Page - User View
@app.route('/')
def home():
    conn = get_db_connection()
    cars = conn.execute('SELECT * FROM cars').fetchall()
    conn.close()
    return render_template('home.html', cars=cars)


# Booking Form Page
@app.route('/book/<int:car_id>')
def book_car(car_id):
    conn = get_db_connection()
    car = conn.execute(
        'SELECT * FROM cars WHERE id = ?',
        (car_id,)
    ).fetchone()
    conn.close()

    if car is None:
        flash('Car not found!')
        return redirect(url_for('home'))

    return render_template('booking_form.html', car=car)


# Submit Booking
@app.route('/book/submit', methods=['POST'])
def submit_booking():
    car_id = request.form['car_id']
    user_name = request.form['user_name']
    pickup_location = request.form['pickup_location']
    destination = request.form['destination']

    conn = get_db_connection()
    conn.execute(
        '''
        INSERT INTO bookings (car_id, user_name, pickup_location, destination)
        VALUES (?, ?, ?, ?)
        ''',
        (car_id, user_name, pickup_location, destination)
    )
    conn.commit()
    conn.close()

    flash('Booking submitted successfully!')
    return redirect(url_for('home'))


# Admin Login
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_logged_in' in session:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        if (
            request.form['email'] == ADMIN_EMAIL and
            request.form['password'] == ADMIN_PASSWORD
        ):
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid email or password!')

    return render_template('login.html', user_type='admin')


# Admin Dashboard
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    conn = get_db_connection()

    bookings = conn.execute(
        '''
        SELECT bookings.*, cars.name AS car_name
        FROM bookings
        JOIN cars ON bookings.car_id = cars.id
        ORDER BY bookings.created_at DESC
        '''
    ).fetchall()

    drivers = conn.execute('SELECT * FROM drivers').fetchall()

    conn.close()

    return render_template(
        'admin_dashboard.html',
        bookings=bookings,
        drivers=drivers
    )


# Create Driver
@app.route('/admin/create_driver', methods=['POST'])
def create_driver():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    username = request.form['username']
    password = request.form['password']

    conn = get_db_connection()
    try:
        conn.execute(
            'INSERT INTO drivers (username, password) VALUES (?, ?)',
            (username, password)
        )
        conn.commit()
        flash('Driver account created successfully!')
    except sqlite3.IntegrityError:
        flash('Username already exists!')
    finally:
        conn.close()

    return redirect(url_for('admin_dashboard'))


# Assign Booking to Driver
@app.route('/admin/assign_booking', methods=['POST'])
def assign_booking():
    if 'admin_logged_in' not in session:
        return redirect(url_for('admin_login'))

    booking_id = request.form['booking_id']
    driver_id = request.form['driver_id']

    conn = get_db_connection()
    conn.execute(
        '''
        UPDATE bookings
        SET status = 'assigned', driver_id = ?
        WHERE id = ?
        ''',
        (driver_id, booking_id)
    )
    conn.commit()
    conn.close()

    flash('Booking assigned to driver!')
    return redirect(url_for('admin_dashboard'))


# Admin Logout
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Logged out successfully!')
    return redirect(url_for('admin_login'))


# Driver Login
@app.route('/driver/login', methods=['GET', 'POST'])
def driver_login():
    if 'driver_id' in session:
        return redirect(url_for('driver_dashboard'))

    if request.method == 'POST':
        conn = get_db_connection()
        driver = conn.execute(
            'SELECT * FROM drivers WHERE username = ? AND password = ?',
            (request.form['username'], request.form['password'])
        ).fetchone()
        conn.close()

        if driver:
            session['driver_id'] = driver['id']
            session['driver_username'] = driver['username']
            return redirect(url_for('driver_dashboard'))
        else:
            flash('Invalid username or password!')

    return render_template('login.html', user_type='driver')


# Driver Dashboard
@app.route('/driver/dashboard')
def driver_dashboard():
    if 'driver_id' not in session:
        return redirect(url_for('driver_login'))

    conn = get_db_connection()
    bookings = conn.execute(
        '''
        SELECT bookings.*, cars.name AS car_name
        FROM bookings
        JOIN cars ON bookings.car_id = cars.id
        WHERE bookings.driver_id = ?
        ORDER BY bookings.created_at DESC
        ''',
        (session['driver_id'],)
    ).fetchall()
    conn.close()

    return render_template(
        'driver_dashboard.html',
        bookings=bookings,
        driver_username=session['driver_username']
    )


# Complete Journey
@app.route('/driver/complete_journey/<int:booking_id>')
def complete_journey(booking_id):
    if 'driver_id' not in session:
        return redirect(url_for('driver_login'))

    conn = get_db_connection()
    conn.execute(
        '''
        UPDATE bookings
        SET status = 'completed'
        WHERE id = ? AND driver_id = ?
        ''',
        (booking_id, session['driver_id'])
    )
    conn.commit()
    conn.close()

    flash('Journey marked as completed!')
    return redirect(url_for('driver_dashboard'))


# Complete Payment
@app.route('/driver/complete_payment/<int:booking_id>')
def complete_payment(booking_id):
    if 'driver_id' not in session:
        return redirect(url_for('driver_login'))

    conn = get_db_connection()
    conn.execute(
        '''
        UPDATE bookings
        SET payment_status = 'completed'
        WHERE id = ? AND driver_id = ?
        ''',
        (booking_id, session['driver_id'])
    )
    conn.commit()
    conn.close()

    flash('Payment marked as completed!')
    return redirect(url_for('driver_dashboard'))


# Driver Logout
@app.route('/driver/logout')
def driver_logout():
    session.pop('driver_id', None)
    session.pop('driver_username', None)
    flash('Logged out successfully!')
    return redirect(url_for('driver_login'))


# Run Application
if __name__ == '__main__':
    app.run(debug=True)

from flask import Flask, request, render_template, redirect, session
import smtplib
import csv
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


# flights.csv, my_flights.html and /my-flights route added. Static domain applied.

app = Flask(__name__)
app.secret_key = 'super_secret_key'
ngrokAdress = 'https://treefrog-patient-shepherd.ngrok-free.app'  # Run in CMD: ngrok http 5000 --domain=treefrog-patient-shepherd.ngrok-free.app

def check_credentials(username, password):
    try:
        with open("users.csv", "r", encoding="utf-8") as file:
            reader = csv.reader(file)

            for row in reader:
                if row and row[0] == username and row[10] == password:
                    return True
    except FileNotFoundError:
        pass

    return False


def send_email(recipient_email, subject, body):
    sender_email = "project@gmail.com"
    app_password = "******"

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg['Subject'] = subject

    msg.attach(MIMEText(body, 'html'))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, app_password)
            server.send_message(msg)
            print("Email sent.")
    except Exception as e:
        print("Email sending failed:", e)


@app.route('/')
@app.route('/index')
def index():
    email = session.get('user_email')
    return render_template('index.html', email=email)


@app.route('/AdminIndex')
def AdminIndex():
    return render_template('AdminIndex.html')


@app.route('/settings')
def settings():
    email = session.get('user_email')
    if not email:
        return redirect('/login')
    return render_template('settings.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_email = request.form['user_email']
        password = request.form['password']
        if check_credentials(user_email, password):
            if user_email == 'admin' and password == 'admin123':
                # Print to terminal
                print(f"Username: {user_email}")
                print(f"Password: {password}")

                session['user_email'] = user_email
                session['role'] = 'admin'
                # Redirect to admin homepage
                return redirect('/AdminIndex')
            else:
                # Print to terminal
                print(f"Username: {user_email}")
                print(f"Password: {password}")

                session['user_email'] = user_email
                session['role'] = 'end user'

                return redirect('/index')
        else:
            print("Invalid username or password")
            return render_template('login.html', error="Invalid login!")

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Get form data
        first = request.form.get('first_name', '').strip()
        last = request.form.get('last_name', '').strip()
        birth_date = request.form.get('birth_date', '').strip()
        birth_country = request.form.get('birth_country', '').strip()
        birth_city = request.form.get('birth_city', '').strip()
        gender = request.form.get('gender', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip().replace('\n', ' ').replace('\r', '')
        phone = request.form.get('phone', '').strip()
        role = "end user"

        # Check mandatory fields
        if not all([first, last, birth_date, birth_country, birth_city, gender, email]):
            return render_template("register.html", error="Please fill in all required fields.")

        if '@' not in email or '.' not in email:
            return render_template("register.html", error="Please enter a valid email address.")

        # Check if email already exists
        for filename in ["users.csv", "pending_users.csv"]:
            if os.path.exists(filename):
                with open(filename, "r", encoding="utf-8") as file:
                    reader = csv.reader(file)
                    for row in reader:
                        if row and row[0] == email:
                            return render_template("register.html", error="This email is already registered or pending approval.")

        # Assign empty values to optional fields
        address = address if address else ""
        phone = phone if phone else ""

        # Write to pending_users.csv
        with open("pending_users.csv", "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([email, first, last, birth_date, birth_country, birth_city, gender, address, phone, role])

        # Send email
        link = f"{ngrokAdress}/create-password?email={email}"
        subject = "Set Your Password"
        body = f"""
        <h2>Hello {first},</h2>
        <p>Your registration has been received.</p>
        <p>Please click the link below to set your password:</p>
        <a href="{link}">{link}</a>
        """
        send_email(email, subject, body)

        return render_template("register.html", success="Registration successful! Please check your email.")

    return render_template("register.html")


@app.route('/create-password', methods=['GET', 'POST'])
def create_password():
    email = request.args.get('email', '').strip()

    if not email:
        return "Invalid link!", 400

    if request.method == 'POST':
        pw1 = request.form.get('password1')
        pw2 = request.form.get('password2')

        if pw1 != pw2:
            return render_template("create_password.html", error="Passwords do not match!", email=email)

        user_data = None
        updated_rows = []

        # 1️⃣ Find user in pending_users.csv
        with open("pending_users.csv", "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            for row in reader:
                if row and row[0] == email:
                    user_data = row
                else:
                    updated_rows.append(row)

        if not user_data:
            return "User not found or link is invalid.", 404

        # 2️⃣ Update pending_users.csv (remove user)
        with open("pending_users.csv", "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerows(updated_rows)

        # 3️⃣ Add user to users.csv with password
        with open("users.csv", "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(user_data + [pw1])

        # 4️⃣ Redirect to login
        return redirect('/login')

    return render_template("create_password.html", email=email)


@app.route('/my-flights')
def my_flights():
    email = session.get('user_email')
    if not email:
        return redirect('/login')

    flights = []
    with open("flights.csv", "r", encoding="utf-8") as file:
        reader = csv.reader(file)
        for row in reader:
            if row[0] == email:
                flights.append({
                    'flight': row[1],
                    'from': row[2],
                    'to': row[3],
                    'date': row[4],
                    'time': row[5]
                })

    return render_template("my_flights.html", flights=flights, email=email)


@app.route('/delete-account', methods=['GET', 'POST'])
def delete_account():
    email = session.get('user_email')
    if not email:
        return redirect('/login')

    if request.method == 'POST':
        pw1 = request.form.get('password1')
        pw2 = request.form.get('password2')

        if pw1 != pw2:
            return render_template('delete_account.html', error="Passwords do not match!")

        updated_rows = []
        deleted = False

        if not os.path.exists("users.csv"):
            return render_template('delete_account.html', error="User list not found.")

        with open("users.csv", "r", encoding="utf-8") as file:
            reader = csv.reader(file)
            for row in reader:
                if row and row[0] == email and row[-1] == pw1:
                    deleted = True
                    continue  # skip this user (delete)
                updated_rows.append(row)

        if deleted:
            with open("users.csv", "w", newline='', encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerows(updated_rows)

            session.clear()
            return redirect('/')
        else:
            return render_template('delete_account.html', error="Incorrect password!")

    return render_template('delete_account.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)

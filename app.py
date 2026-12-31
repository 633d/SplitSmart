from flask import flash

# Import CS50's SQL library to interact with our SQLite database
from cs50 import SQL

from decimal import Decimal, InvalidOperation

# Import Flask utilities for routing, templates, forms, redirects, and sessions
from flask import Flask, render_template, request, redirect, session

# Import functions for securely hashing and verifying passwords
from werkzeug.security import generate_password_hash, check_password_hash


# Initialize the Flask application
app = Flask(__name__)

# Secret key used to sign session cookies and prevent tampering
# Development only: move this to an environment variable before deployment
app.secret_key = "dev-secret-key"

# Connect the application to the SplitSmart SQLite database
db = SQL("sqlite:///splitsmart.db")


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def splitsmart():
    # Temporary homepage until the dashboard is implemented
    return render_template("index.html")


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    # POST means the user submitted the registration form
    if request.method == "POST":

        # Retrieve the values entered into the HTML form
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        # Validate that all required fields are provided
        if not username:
            return "Username is required"

        elif not password:
            return "Password is required"

        elif not confirmation:
            return "Confirmation is required"

        # Ensure the password and confirmation match
        elif password != confirmation:
            return "Passwords must match"

        # Check whether the username already exists in the database
        repeated_user = db.execute(
            "SELECT username FROM users WHERE username = ?",
            username
        )

        # A non-empty result means the username is already taken
        if repeated_user:
            return "Username already exists"

        # Hash the password so the original password is never stored
        hashed_password = generate_password_hash(password)

        # Create a new user with their username and hashed password
        db.execute(
            "INSERT INTO users(username, hash) VALUES(?, ?)",
            username,
            hashed_password
        )

        # Redirect after successful registration
        return redirect("/login")

    else:
        # GET request: display the registration form
        return render_template("register.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    # Clear any existing login session before authentication
    session.clear()

    if request.method == "POST":

        # Retrieve login credentials from the submitted form
        username = request.form.get("username")
        password = request.form.get("password")

        # Validate required credentials
        if not username:
            return "Username required"

        elif not password:
            return "Password required"

        # Retrieve the user's ID and stored password hash
        user = db.execute(
            "SELECT id, hash FROM users WHERE username = ?",
            username
        )

        # An empty list means no matching account was found
        if not user:
            return "Username does not exist"

        # Compare the entered password against the stored hash
        if not check_password_hash(user[0]["hash"], password):
            return "Invalid password"

        # Store the authenticated user's ID in the session
        # This allows other routes to identify the logged-in user
        session["user_id"] = user[0]["id"]

        return redirect("/groups")

    else:
        # GET request: display the login form
        return render_template("login.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    # Remove the logged-in user's session information
    session.clear()

    # Redirect to the homepage after logout
    return redirect("/")


# --------------------------------------------------
# GROUPS: CREATE AND LIST
# --------------------------------------------------

@app.route("/groups", methods=["GET", "POST"])
def groups():

    # Prevent unauthenticated users from accessing group functionality
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        # Retrieve the new group's name from the form
        name = request.form.get("name")

        if not name:
            return "Enter group name"

        # Create the group and associate it with the logged-in creator
        # db.execute returns the newly inserted group's ID
        group_id = db.execute(
            "INSERT INTO groups(name, creator_id) VALUES (?, ?)",
            name,
            session["user_id"]
        )

        # Automatically add the creator as the group's first member
        db.execute(
            "INSERT INTO group_members(group_id, user_id) VALUES(?, ?)",
            group_id,
            session["user_id"]
        )

        # Redirect to the group listing after creation
        return redirect("/groups")

    else:

        # Retrieve only groups that the logged-in user belongs to
        # JOIN connects each group to its corresponding membership records
        groups = db.execute(
            """
            SELECT groups.id, groups.name
            FROM groups
            JOIN group_members
            ON groups.id = group_members.group_id
            WHERE group_members.user_id = ?
            """,
            session["user_id"]
        )

        # Pass the list of groups to the Jinja template
        return render_template("groups.html", groups=groups)


# --------------------------------------------------
# INDIVIDUAL GROUP PAGE
# --------------------------------------------------

# Dynamic route: /groups/2 passes the integer 2 into group_id
@app.route("/groups/<int:group_id>")
def group(group_id):

    # Require login before displaying group information
    if "user_id" not in session:
        return redirect("/login")

    # Retrieve the requested group only if the logged-in user is a member
    # JOIN connects groups with their membership records
    # Both conditions must match: group ID and current user ID
    group = db.execute(
        """
        SELECT groups.id, groups.name
        FROM groups
        JOIN group_members
        ON groups.id = group_members.group_id
        WHERE groups.id = ?
        AND group_members.user_id = ?
        """,
        group_id,
        session["user_id"]
    )

    # An empty result means the group doesn't exist or access is unauthorized
    if not group:
        return "Group not found", 404

    members = db.execute(
        """
        SELECT users.id, users.username
        FROM users
        JOIN group_members
        ON users.id = group_members.user_id
        WHERE group_members.group_id = ?
        """,
        group_id
    )

    expenses = db.execute(
        """
        SELECT expenses.id,
            expenses.description,
            expenses.amount,
            expenses.timestamp,
            users.username AS payer
        FROM expenses
        JOIN users ON expenses.payer_id = users.id
        WHERE expenses.group_id = ?
        ORDER BY expenses.timestamp DESC, expenses.id DESC
        """,
        group_id
    )

    paid_rows = db.execute(
        """
        SELECT payer_id AS user_id, SUM(amount) AS total_paid
        FROM expenses
        WHERE group_id = ?
        GROUP BY payer_id
        """,
        group_id
    )

    owed_rows = db.execute(
        """
        SELECT ep.user_id, SUM(ep.share_amount) AS total_owed
        FROM expense_participants ep
        JOIN expenses e ON ep.expense_id = e.id
        WHERE e.group_id = ?
        GROUP BY ep.user_id
        """,
        group_id
    )

    paid = {
        row["user_id"]: row["total_paid"]
        for row in paid_rows
    }

    owed = {
        row["user_id"]: row["total_owed"]
        for row in owed_rows
    }

    balances = {}

    for member in members:
        user_id = member["id"]

        total_paid = paid.get(user_id, 0)
        total_owed = owed.get(user_id, 0)

        balances[user_id] = total_paid - total_owed

    previous_settlements = db.execute(
        """
        SELECT sender_id, receiver_id, amount
        FROM settlements
        WHERE group_id = ?
        """,
        group_id
    )

    for settlement in previous_settlements:
        balances[settlement["sender_id"]] += settlement["amount"]
        balances[settlement["receiver_id"]] -= settlement["amount"]

    creditors = []
    debtors = []

    for user_id, balance in balances.items():
        if balance > 0:
            # Add this person to creditors
            creditors.append({"user_id": user_id, "amount": balance})

        elif balance < 0:
            # Add this person to debtors
            debtors.append({"user_id": user_id, "amount": -balance})

    suggested_settlements = []

    i = 0
    j = 0

    while i < len(debtors) and j < len(creditors):

        debtor = debtors[i]
        creditor = creditors[j]

        amount = min(debtor["amount"], creditor["amount"])

        suggested_settlements.append({
            "sender_id": debtor["user_id"],
            "receiver_id": creditor["user_id"],
            "amount": amount
        })

        debtor["amount"] -= amount
        creditor["amount"] -= amount

        if debtor["amount"] == 0:
            i += 1

        if creditor["amount"] == 0:
            j += 1

    usernames = {
        member["id"]: member["username"]
        for member in members
    }


    return render_template(
        "group.html",
        group=group[0],
        members=members,
        expenses=expenses,
        balances=balances,
        suggested_settlements=suggested_settlements,
        usernames=usernames
    )


@app.route("/groups/<int:group_id>/members", methods=["POST"])
def add_member(group_id):

    # 1. Check login
    if "user_id" not in session:
        return redirect("/login")

    # 2. Retrieve the group's creator
    creator = db.execute(
        "SELECT creator_id FROM groups WHERE id = ?",
        group_id
    )

    # 3. Check group existence
    if not creator:
        return "Group not found", 404

    # 4. Check permission
    if creator[0]["creator_id"] != session["user_id"]:
        return "Only creator can add members", 403

    # 5. Retrieve username
    username = request.form.get("username", "").strip()

    # 6. Validate username
    if not username:
        return "Username required", 400

    # 7. Find the user
    user = db.execute(
        "SELECT id FROM users WHERE username = ?",
        username
    )

    if not user:
        return "User not found", 404

    existing = db.execute(
    """
    SELECT user_id FROM group_members
    WHERE group_id = ?
    AND user_id = ?
    """,
    group_id,
    user[0]["id"]
    )

    if existing:
        return "Already a member", 409


    db.execute(
        "INSERT INTO group_members (group_id, user_id) VALUES(?, ?)",
        group_id,
        user[0]["id"]
    )

    return redirect(f"/groups/{group_id}")


@app.route("/groups/<int:group_id>/expenses", methods=["POST"])
def add_expense(group_id):

    # 1. Check if the user is logged in
    if "user_id" not in session:
        return redirect("/login")

    # 2. Check if the logged-in user belongs to this group
    membership = db.execute(
        """
        SELECT user_id FROM group_members
        WHERE group_id = ? AND user_id = ?
        """,
        group_id,
        session["user_id"]
    )

    if not membership:
        return "Group not found", 404

    # 3. Retrieve form data
    description = request.form.get("description", "").strip()
    amount = request.form.get("amount", "").strip()
    payer = request.form.get("payer_id")
    participants = request.form.getlist("participants")

    # 4. Validate required fields
    if not description:
        return "Description required", 400

    if not amount:
        return "Amount required", 400

    if not participants:
        return "Select at least one participant", 400

    if not payer:
        return "Select a payer", 400

    # 5. Convert rupees into integer paise
    try:
        rupees = Decimal(amount)
        paise = rupees * 100

        if (
            not rupees.is_finite()
            or rupees <= 0
            or paise != paise.to_integral_value()
        ):
            return "Enter a valid positive amount with at most 2 decimal places", 400

        amount_paise = int(paise)

    except InvalidOperation:
        return "Invalid amount", 400

    # 6. Convert payer and participant IDs into integers
    try:
        payer_id = int(payer)
        participant_ids = [int(user_id) for user_id in participants]

    except (ValueError, TypeError):
        return "Invalid payer or participant ID", 400

    # 7. Reject duplicate participants
    if len(participant_ids) != len(set(participant_ids)):
        return "Duplicate participants selected", 400

    # 8. Retrieve valid group members
    members = db.execute(
        "SELECT user_id FROM group_members WHERE group_id = ?",
        group_id
    )

    member_ids = {member["user_id"] for member in members}

    # 9. Verify payer belongs to the group
    if payer_id not in member_ids:
        return "Payer is not a group member", 400

    # 10. Verify all participants belong to the group
    if not all(user_id in member_ids for user_id in participant_ids):
        return "Invalid participant", 400

    # 11. Calculate equal shares
    count = len(participant_ids)

    base_share = amount_paise // count
    remainder = amount_paise % count

    shares = []

    for i in range(count):
        share = base_share

        if i < remainder:
            share += 1

        shares.append(share)

    # 12. Save the expense and participant shares to SQLite
    expense_id = db.execute(
        """
        INSERT INTO expenses (group_id, description, payer_id, amount)
        VALUES (?, ?, ?, ?)
        """,
        group_id,
        description,
        payer_id,
        amount_paise
    )

    for user_id, share in zip(participant_ids, shares):
        db.execute(
            """
            INSERT INTO expense_participants
            (expense_id, user_id, share_amount)
            VALUES (?, ?, ?)
            """,
            expense_id,
            user_id,
            share
        )

    return redirect(f"/groups/{group_id}")


@app.route("/groups/<int:group_id>/settlements", methods=["POST"])
def record_settlement(group_id):

    if "user_id" not in session:
        return redirect("/login")

    sender_id = request.form.get("sender_id")
    receiver_id = request.form.get("receiver_id")
    amount = request.form.get("amount")

    if not sender_id or not receiver_id or not amount:
        return "All fields are required", 400

    try:
        sender_id = int(sender_id)
        receiver_id = int(receiver_id)
        rupees = Decimal(amount)

        if not rupees.is_finite() or rupees.as_tuple().exponent < -2:
            return "Enter a valid amount with at most two decimal places", 400

        amount_paise = int(rupees * 100)

    except (ValueError, InvalidOperation):
        return "Invalid settlement data", 400

    if amount_paise <= 0:
        return "Amount must be greater than zero", 400

    if sender_id == receiver_id:
        return "Sender and receiver cannot be the same person", 400

    members = db.execute(
        "SELECT user_id FROM group_members WHERE group_id = ?",
        group_id
    )

    member_ids = {member["user_id"] for member in members}

    if session["user_id"] not in member_ids:
        return "Access denied", 403

    if sender_id not in member_ids or receiver_id not in member_ids:
        return "Both users must belong to the group", 400

    if session["user_id"] != sender_id:
        return "You can only record payments you made", 403

    paid_rows = db.execute(
        """
        SELECT payer_id AS user_id, SUM(amount) AS total_paid
        FROM expenses
        WHERE group_id = ?
        GROUP BY payer_id
        """,
        group_id
    )

    owed_rows = db.execute(
        """
        SELECT ep.user_id, SUM(ep.share_amount) AS total_owed
        FROM expense_participants ep
        JOIN expenses e ON ep.expense_id = e.id
        WHERE e.group_id = ?
        GROUP BY ep.user_id
        """,
        group_id
    )

    paid = {row["user_id"]: row["total_paid"] for row in paid_rows}
    owed = {row["user_id"]: row["total_owed"] for row in owed_rows}

    balances = {}

    for user_id in member_ids:
        balances[user_id] = paid.get(user_id, 0) - owed.get(user_id, 0)

    previous_settlements = db.execute(
        """
        SELECT sender_id, receiver_id, amount
        FROM settlements
        WHERE group_id = ?
        """,
        group_id
    )

    for settlement in previous_settlements:
        balances[settlement["sender_id"]] += settlement["amount"]
        balances[settlement["receiver_id"]] -= settlement["amount"]

    sender_balance = balances[sender_id]
    receiver_balance = balances[receiver_id]

    if sender_balance >= 0:
        return "Sender has no outstanding debt", 400

    if receiver_balance <= 0:
        return "Receiver is not owed money", 400

    if amount_paise > min(-sender_balance, receiver_balance):
        return "Settlement amount exceeds the outstanding balance", 400

    db.execute(
        """
        INSERT INTO settlements (group_id, sender_id, receiver_id, amount)
        VALUES (?, ?, ?, ?)
        """,
        group_id,
        sender_id,
        receiver_id,
        amount_paise
    )

    return redirect(f"/groups/{group_id}")

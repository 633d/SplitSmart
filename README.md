# SplitSmart
#### Video Demo: https://youtu.be/0RN26FIvB9s
#### Description:

SplitSmart is a web application developed as my CS50x final project. It is designed to make sharing expenses among groups of people easier by keeping track of expenses, calculating individual shares, maintaining balances, and suggesting settlements. When friends, roommates, or other groups share costs, it can become difficult to remember who paid, who participated in an expense, and how much each person owes. SplitSmart addresses this problem by organizing shared expenses in one place and helping group members understand their financial obligations.

## Features

SplitSmart includes user registration, login, and logout functionality. Users can create accounts and access the application's group and expense-management features after logging in. Passwords are hashed before being stored in the database rather than being saved as plain text.

Users can create expense groups and add registered users as members. Within a group, members can record expenses and select which participants should share each expense. This allows an expense to be shared among the relevant people instead of automatically charging every member of the group.

The application calculates each participant's share of an expense and maintains the resulting balances. It identifies which members owe money and which members should receive money. SplitSmart also generates suggested settlements to help group members understand how outstanding debts can be repaid. Users can record settlement payments, and the application validates them against the outstanding balances to prevent invalid repayments.

## Technologies Used

- **Python:** Implements the application's backend logic, calculations, and validation.
- **Flask:** Handles HTTP requests, application routes, and page rendering.
- **SQLite:** Stores user accounts, groups, memberships, expenses, participants, and settlements.
- **CS50 SQL Library:** Provides the interface used for database operations.
- **HTML:** Defines the structure of the application's pages.
- **CSS and Bootstrap:** Provide styling, responsive layouts, and reusable interface components.
- **Jinja:** Renders dynamic HTML templates and displays information supplied by Flask.
- **Werkzeug:** Provides password-hashing and password-verification functions.

## Project Structure

- **`app.py`** contains the main Flask application. It defines the routes used for authentication, group management, expense recording, balance calculations, and settlements. It also performs server-side validation and communicates with the database.
- **`splitsmart.db`** is the SQLite database used to persist application data, including users, groups, group memberships, expenses, expense participants, and settlements.
- **`templates/`** contains the HTML templates rendered by Flask using Jinja. These templates provide the pages and forms used to navigate the application and interact with its features.
- **`README.md`** documents the project, its functionality, technologies, and design decisions.

## How the Application Works

A user begins by registering for an account and logging in. After authentication, the user can create a group and add other registered users to it. Group members can then record shared expenses, specify the participants responsible for each expense, and enter the amount paid.

SplitSmart calculates the share assigned to each participant and uses the recorded expenses and settlements to determine the group's current balances. The balance information shows who owes money and who is owed money. Based on these balances, the application suggests settlements that can simplify the repayment process. When a user records a settlement, the application checks the payment details and verifies that the proposed repayment is consistent with the outstanding balance before saving it.

## Design Decisions

One important design decision was to represent monetary amounts using integer paise rather than relying on floating-point arithmetic. Since currency calculations require precision, this approach helps avoid rounding errors when splitting expenses. When an amount cannot be divided evenly, the application distributes the remaining paise among participants so that the individual shares add up to the original amount.

Password hashing was another important decision. Storing hashed passwords instead of plain-text passwords improves the security of user accounts. Parameterized SQL queries are used for database operations to separate SQL statements from user-supplied values and reduce the risk of SQL injection.

The application also performs server-side validation of expense and settlement data. This is important because input received from a browser should not be trusted without verification. Flask and Jinja separate backend processing from the HTML presentation, making the application easier to organize and maintain. Bootstrap provides reusable styling components and helps keep the interface consistent across pages.

## Purpose and Learning Outcomes

Developing SplitSmart allowed me to apply concepts from CS50x to a practical web application. The project brought together Python programming, relational database design, SQL queries, authentication, HTTP routing, HTML templates, and server-side validation. It also required thinking about how shared expenses should be represented mathematically and how balances and repayments should be validated.

SplitSmart represents my effort to turn the concepts learned throughout CS50x into a functional application that solves a practical problem. It provided experience in connecting a database to a web application, handling user input, organizing application logic, and making design decisions that affect correctness, security, and usability.

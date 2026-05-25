# Deployment Guide: PythonAnywhere

This guide explains how to deploy this Flask and MySQL application to PythonAnywhere.

---

## Prerequisites
1. A **PythonAnywhere** account (Free or Paid). Register at [pythonanywhere.com](https://www.pythonanywhere.com/).
2. A GitHub repository containing your codebase (or zip/upload files manually).

---

## Step 1: Create a MySQL Database on PythonAnywhere

1. Log in to PythonAnywhere and go to the **Databases** tab.
2. Under **MySQL password**, set a password for your MySQL database. Keep note of this password!
3. Under **Create a database**, type `final_db` and click **Create**.
4. The database will be created with the name `<your-username>$final_db`.
5. Note the **Database host** (usually `<your-username>.mysql.pythonanywhere-services.com`) and **Username** (which is `<your-username>`).

---

## Step 2: Upload Your Code & Open a Bash Console

You can either clone your repository or upload the files. Cloning via Git is highly recommended:

1. On PythonAnywhere, go to the **Consoles** tab and click on **Bash**.
2. Clone your repository into a subdirectory (e.g., `final-minor-quiz`):
   ```bash
   git clone <your-github-repo-url> final-minor-quiz
   ```
3. Navigate into your cloned folder:
   ```bash
   cd final-minor-quiz
   ```

---

## Step 3: Create a Virtual Environment and Install Dependencies

In the PythonAnywhere Bash console, run:

1. Create a virtual environment using Python 3.11:
   ```bash
   mkvirtualenv --python=/usr/bin/python3.11 my-quiz-env
   ```
   *Note: This automatically activates the virtual environment (you will see `(my-quiz-env)` in the command prompt).*
2. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

---

## Step 4: Configure the Environment Variables (`.env`)

Create a `.env` file in the root of the project (`/home/<your-username>/final-minor-quiz/`):

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Edit the `.env` file using the terminal text editor:
   ```bash
   nano .env
   ```
3. Set your environment configurations. Change the `DATABASE_URL` line to target PythonAnywhere's MySQL service:
   ```env
   SECRET_KEY=some-super-random-key-string-here
   DATABASE_URL=mysql+pymysql://<your-username>:<your-mysql-password>@<your-username>.mysql.pythonanywhere-services.com/<your-username>$final_db
   ```
   *Replace `<your-username>` and `<your-mysql-password>` with your actual PythonAnywhere database values.*
4. Save and exit (in Nano, press `Ctrl + O`, `Enter` to save, and `Ctrl + X` to exit).

---

## Step 5: Initialize the Database

In the active virtual environment console, run:
```bash
python init_db.py
```
This script will verify your database connection, create all SQL tables using SQLAlchemy, and seed the default administrator credentials:
- **Email:** `admin@quiz.com`
- **Password:** `admin123`

---

## Step 6: Create the Web App on PythonAnywhere

1. Go to the **Web** tab in PythonAnywhere and click **Add a new web app**.
2. Select **Manual Configuration** (do not select Flask, as we will use our own virtual environment and custom WSGI structure).
3. Select **Python 3.11**.
4. Once the web app is created, configure the following fields in the Web Tab:
   - **Source code directory:** `/home/<your-username>/final-minor-quiz`
   - **Working directory:** `/home/<your-username>/final-minor-quiz`
   - **Virtualenv path:** `/home/<your-username>/.virtualenvs/my-quiz-env`

---

## Step 7: Configure the WSGI Configuration File

1. In the Web Tab, find the **WSGI configuration file** link (usually looking like `/var/www/<your-username>_pythonanywhere_com_wsgi.py`) and click it.
2. Delete everything inside that file and replace it with:
   ```python
   import sys
   import os

   # Add project directory to sys.path
   project_home = '/home/<your-username>/final-minor-quiz'
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   # Load environment variables
   from dotenv import load_dotenv
   load_dotenv(os.path.join(project_home, '.env'))

   # Import Flask app and Flask-SocketIO instance
   from app import create_app
   application = create_app()
   ```
   *Remember to replace `<your-username>` with your actual PythonAnywhere username.*
3. Save the WSGI file.

---

## Step 8: Reload and Access the Site

1. Go back to the **Web** tab.
2. Click the green **Reload** button at the top.
3. Access your live website at: `http://<your-username>.pythonanywhere.com/`
4. Log in using `admin@quiz.com` and `admin123`!

---

> [!NOTE]
> Since this project uses Flask-SocketIO, certain real-time features require WebSockets. PythonAnywhere currently has limited WebSocket support (WebSockets only work on paid accounts behind specific configurations). However, Flask-SocketIO will automatically fall back to standard HTTP long-polling over HTTP/S, which works fully on PythonAnywhere.

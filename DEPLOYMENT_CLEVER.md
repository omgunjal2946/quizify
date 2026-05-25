# Deployment Guide: Clever Cloud (Free Python & MySQL Hosting)

This guide explains how to deploy your Flask and MySQL application completely for free to Clever Cloud using Git.

---

## Step 1: Create a Clever Cloud Account
1. Go to [clever-cloud.com](https://www.clever-cloud.com/) and sign up for a free account.
2. Log in to the Clever Cloud Console.

---

## Step 2: Create a Free MySQL Database Add-on
1. In the console, click **Create...** in the top right, then select **an add-on**.
2. Select **MySQL**.
3. Choose the **Dev** plan (which is **Free** and gives you a 10MB MySQL database).
4. Name your database (e.g., `quizify-db`), select a region close to you, and click **Create**.
5. Once created, note that this database has its own credentials, but we will link it automatically!

---

## Step 3: Create a Python Application
1. Click **Create...** in the top right, then select **an application**.
2. Select **Brand new application** and choose **Git** as the deployment method.
3. Select **Python** as your runtime.
4. Choose the **Nano** instance size (which has a free usage credits budget for new accounts and is perfect for this app).
5. Name your application (e.g., `quizify`) and click **Create**.

---

## Step 4: Link the Database to the Application
This is where the magic happens. By linking the database, Clever Cloud will inject the database credentials directly into your application environment:
1. In your Python application dashboard, go to the left sidebar and click **Service dependencies**.
2. Click **Link an add-on**.
3. Select the MySQL database you created in Step 2.
4. Click **Link**.
5. The connection credentials (`MYSQL_ADDON_HOST`, `MYSQL_ADDON_USER`, etc.) are now automatically injected into your app. Our code in `config.py` is configured to auto-detect these variables and connect instantly!

---

## Step 5: Configure Application Environment Variables
We need to tell Clever Cloud which Python version to run and how to automatically initialize the database:
1. Go to the left sidebar of your Python application and click **Environment variables**.
2. Click **Add a variable** and configure the following:
   - **Name**: `PYTHON_VERSION`
   - **Value**: `3.11`
3. Add a second variable to automatically run the database setup script during deployment:
   - **Name**: `CC_POST_BUILD_HOOK`
   - **Value**: `python init_db.py`
4. Click **Save** in the bottom right.

---

## Step 6: Deploy Your Code
Clever Cloud deployments are managed via standard Git push:
1. Under the **Git** section of your Clever Cloud application dashboard, copy the Git remote URL (it looks like `git+ssh://git@push.clever-cloud.com/app_xxxx.git`).
2. Open your local terminal/command prompt in your project root and add the Clever Cloud remote:
   ```bash
   git remote add clever <paste-your-clever-git-remote-url-here>
   ```
3. Push your code to Clever Cloud:
   ```bash
   git push clever main
   ```
4. Clever Cloud will start installing your dependencies from `requirements.txt`, run `init_db.py` to set up your tables, and spin up the server.

Once the deployment completes, your site will be live at the domain shown on your Clever Cloud application dashboard! The default administrator credentials will be:
- **Email:** `admin@quiz.com`
- **Password:** `admin123`

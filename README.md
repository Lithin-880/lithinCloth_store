# Clothing Store Showcase Website

A simple Flask website that shows the items in a clothing store. No customer login, cart or payments: people browse online, then visit the store.

## Files

```
app.py              all the Python code (pages, admin, database)
requirements.txt    Python packages
store.db            SQLite database (created automatically on first run)
templates/          HTML pages (Jinja2); templates/admin/ is the owner area
static/style.css    your own CSS on top of Bootstrap
static/uploads/     product photos and the banner
```

## Run it on your computer

```bash
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The first run creates the database with 4 categories and 10 sample items.

**Admin:** http://127.0.0.1:5000/admin. The default password is `admin123`.
To change it, set the `ADMIN_PASSWORD` environment variable (and `SECRET_KEY` to any long random text) or edit the two lines near the top of `app.py`.

In the admin you can add, edit and delete items and categories, upload photos, change the banner and edit the store info.

To start with empty data, delete `store.db` and the `sample-*.svg` files in `static/uploads/`, then delete the 10 sample items in the admin.

## Put it online

**Important:** the database and uploaded photos are files. Use a host that keeps files (PythonAnywhere), or on Render add a persistent disk.

### PythonAnywhere (easiest, free plan works)
1. Create an account at pythonanywhere.com and open **Files**, then upload this whole folder (or `git clone` it in a Bash console).
2. In a Bash console: `pip install --user flask`
3. **Web** tab, then **Add a new web app**, choose **Flask**, and pick your Python version.
4. Set the **source code** folder to your project folder. Edit the WSGI file so it contains:
   ```python
   import sys
   sys.path.insert(0, "/home/YOURNAME/clothing-store")
   from app import app as application
   ```
5. In the Web tab, under Environment variables, add `ADMIN_PASSWORD` and `SECRET_KEY`. Click **Reload**.

### Render
1. Put the project on GitHub.
2. On render.com choose **New, then Web Service**, and connect the repository.
3. Build command: `pip install -r requirements.txt`. Start command: `gunicorn app:app`.
4. Add environment variables `ADMIN_PASSWORD` and `SECRET_KEY`.
5. Add a **Disk** (paid) mounted at the project's `static/uploads` folder, or your photos and database changes are lost on every redeploy. The free plan has no disk.

## Where to change things
- Colours and look: `static/style.css`
- Page layout: files in `templates/`
- Currency symbol: the `money_filter` function in `app.py`

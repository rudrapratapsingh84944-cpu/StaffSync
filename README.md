# StaffSync

A small staff management app: employees, daily attendance and leave requests.
Built with Python, Streamlit and SQLite.

## Run

```
pip install -r requirements.txt
export STAFFSYNC_PASSWORD='choose-a-strong-password'
streamlit run app.py
```

Data is saved to `staffsync.db` in the current folder. Don't commit that file.

## Limitations

There is one shared admin password, with no separate user accounts and no limit
on login attempts. Don't store real staff data on a publicly hosted copy.

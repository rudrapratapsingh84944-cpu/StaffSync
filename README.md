# StaffSync

A small staff management app: employees, daily attendance and leave requests.
Built with Python, Streamlit and SQLite.

## Run

```
pip install -r requirements.txt
streamlit run app.py
```

Data is saved to `staffsync.db` in the current folder. Don't commit that file.

## Limitations

There is no login, so anyone who can open the app can view and change data.
Run it locally and add authentication before hosting it.

# SPEC — Freelance Client Tracker

## What it does

A lightweight CLI tool for freelancers to track clients, projects, invoices, and follow-ups.
Stores data in a local SQLite database. No cloud, no subscription, no data leaves the machine.

## What it does NOT do

- Does not send emails or invoices automatically
- Does not sync to any cloud service
- Does not use an LLM
- Does not have a web UI (CLI only)

## Commands

### Add a client
```bash
python tracker.py add-client --name "Acme Corp" --email "billing@acme.com" --rate 75
```

### Add a project
```bash
python tracker.py add-project --client "Acme Corp" --name "Website Redesign" --status active
```

### Add an invoice
```bash
python tracker.py add-invoice --client "Acme Corp" --project "Website Redesign" --amount 1500 --due 2026-02-01
```

### List clients
```bash
python tracker.py list-clients
```

### List invoices
```bash
python tracker.py list-invoices --status unpaid
```

### Mark invoice paid
```bash
python tracker.py mark-paid --invoice-id 1
```

## Exit codes

- `0` — success
- `1` — invalid command or missing arguments
- `2` — database error

## Data model

### clients
- id (INTEGER PRIMARY KEY)
- name (TEXT NOT NULL)
- email (TEXT)
- rate (REAL) — hourly rate in USD
- created_at (TEXT)

### projects
- id (INTEGER PRIMARY KEY)
- client_id (INTEGER REFERENCES clients)
- name (TEXT NOT NULL)
- status (TEXT) — active, completed, cancelled
- created_at (TEXT)

### invoices
- id (INTEGER PRIMARY KEY)
- client_id (INTEGER REFERENCES clients)
- project_id (INTEGER REFERENCES projects)
- amount (REAL NOT NULL)
- status (TEXT) — unpaid, paid, overdue
- due_date (TEXT)
- paid_at (TEXT)
- created_at (TEXT)

## Constraints

- No external API calls
- No file I/O beyond the local SQLite database
- No secrets in output
- Deterministic: same input → same output

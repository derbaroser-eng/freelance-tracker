#!/usr/bin/env python3
"""
tracker.py — lightweight freelance client tracker.

CLI tool with local SQLite storage. No cloud, no subscription.
"""
import argparse
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


def get_db_path(args):
    return args.db if args.db else str(Path.home() / ".freelance-tracker.db")


def init_db(db_path):
    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            rate REAL,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER REFERENCES clients(id),
            name TEXT NOT NULL,
            status TEXT DEFAULT 'active',
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER REFERENCES clients(id),
            project_id INTEGER REFERENCES projects(id),
            amount REAL NOT NULL,
            status TEXT DEFAULT 'unpaid',
            due_date TEXT,
            paid_at TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit()
    return conn


def find_client(conn, name):
    row = conn.execute("SELECT id FROM clients WHERE name = ?", (name,)).fetchone()
    return row[0] if row else None


def cmd_add_client(args):
    conn = init_db(get_db_path(args))
    cur = conn.execute(
        "INSERT INTO clients (name, email, rate) VALUES (?, ?, ?)",
        (args.name, args.email, args.rate)
    )
    conn.commit()
    client = conn.execute("SELECT id, name, email, rate FROM clients WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return {"id": client[0], "name": client[1], "email": client[2], "rate": client[3]}


def cmd_list_clients(args):
    conn = init_db(get_db_path(args))
    rows = conn.execute("SELECT id, name, email, rate FROM clients").fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "email": r[2], "rate": r[3]} for r in rows]


def cmd_add_project(args):
    conn = init_db(get_db_path(args))
    client_id = find_client(conn, args.client)
    if not client_id:
        print(f"error: client '{args.client}' not found", file=sys.stderr)
        return None
    cur = conn.execute(
        "INSERT INTO projects (client_id, name, status) VALUES (?, ?, ?)",
        (client_id, args.name, args.status)
    )
    conn.commit()
    project = conn.execute("SELECT id, name, status FROM projects WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return {"id": project[0], "name": project[1], "status": project[2]}


def cmd_add_invoice(args):
    conn = init_db(get_db_path(args))
    client_id = find_client(conn, args.client)
    if not client_id:
        print(f"error: client '{args.client}' not found", file=sys.stderr)
        return None
    project_id = None
    if args.project:
        row = conn.execute("SELECT id FROM projects WHERE name = ?", (args.project,)).fetchone()
        project_id = row[0] if row else None
    cur = conn.execute(
        "INSERT INTO invoices (client_id, project_id, amount, due_date) VALUES (?, ?, ?, ?)",
        (client_id, project_id, args.amount, args.due)
    )
    conn.commit()
    inv = conn.execute("SELECT id, amount, status, due_date FROM invoices WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return {"id": inv[0], "amount": inv[1], "status": inv[2], "due_date": inv[3]}


def cmd_list_invoices(args):
    conn = init_db(get_db_path(args))
    if args.status:
        rows = conn.execute("SELECT id, amount, status, due_date FROM invoices WHERE status = ?", (args.status,)).fetchall()
    else:
        rows = conn.execute("SELECT id, amount, status, due_date FROM invoices").fetchall()
    conn.close()
    return [{"id": r[0], "amount": r[1], "status": r[2], "due_date": r[3]} for r in rows]


def cmd_mark_paid(args):
    conn = init_db(get_db_path(args))
    conn.execute("UPDATE invoices SET status = 'paid', paid_at = datetime('now') WHERE id = ?", (args.invoice_id,))
    conn.commit()
    inv = conn.execute("SELECT id, status FROM invoices WHERE id = ?", (args.invoice_id,)).fetchone()
    conn.close()
    if not inv:
        print(f"error: invoice {args.invoice_id} not found", file=sys.stderr)
        return None
    return {"id": inv[0], "status": inv[1]}


def main():
    parser = argparse.ArgumentParser(description="Freelance client tracker")
    parser.add_argument("--db", help="Database file path")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("add-client")
    p.add_argument("--name", required=True)
    p.add_argument("--email")
    p.add_argument("--rate", type=float)

    p = sub.add_parser("list-clients")

    p = sub.add_parser("add-project")
    p.add_argument("--client", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--status", default="active")

    p = sub.add_parser("add-invoice")
    p.add_argument("--client", required=True)
    p.add_argument("--project")
    p.add_argument("--amount", type=float, required=True)
    p.add_argument("--due")

    p = sub.add_parser("list-invoices")
    p.add_argument("--status")

    p = sub.add_parser("mark-paid")
    p.add_argument("--invoice-id", type=int, required=True)

    try:
        args = parser.parse_args()
    except SystemExit:
        return 1
    if not args.command:
        parser.print_help()
        return 1

    commands = {
        "add-client": cmd_add_client,
        "list-clients": cmd_list_clients,
        "add-project": cmd_add_project,
        "add-invoice": cmd_add_invoice,
        "list-invoices": cmd_list_invoices,
        "mark-paid": cmd_mark_paid,
    }

    func = commands.get(args.command)
    if not func:
        print(f"error: unknown command '{args.command}'", file=sys.stderr)
        return 1

    result = func(args)
    if result is None:
        return 1
    json.dump(result, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())

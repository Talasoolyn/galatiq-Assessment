"""
Creates inventory.db — the fake "stock list" our validation agent
will check every invoice against.
"""
import sqlite3
import os

DB_PATH = "inventory.db"

# Start fresh each time we run this, so re-running the setup script never leaves stale/duplicate data behind.
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        item  TEXT PRIMARY KEY,
        stock INTEGER NOT NULL
    )
""")

cursor.executemany(
    "INSERT INTO inventory (item, stock) VALUES (?, ?)",
    [
        ("WidgetA", 15),
        ("WidgetB", 10),
        ("GadgetX", 5),
        ("FakeItem", 0),
    ],
)
conn.commit()

print("inventory.db created with the following stock:")
for row in cursor.execute("SELECT item, stock FROM inventory"):
    print(f"  {row[0]:<10} stock: {row[1]}")

conn.close()

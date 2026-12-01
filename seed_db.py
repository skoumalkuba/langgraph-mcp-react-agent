"""Vytvoří ukázkovou SQLite databázi e-shopu: python src/seed_db.py"""
import random
import sqlite3
from pathlib import Path

DB = Path(__file__).parent.parent / "data" / "shop.db"


def main() -> None:
    DB.parent.mkdir(exist_ok=True)
    DB.unlink(missing_ok=True)
    random.seed(42)
    con = sqlite3.connect(DB)
    con.executescript(
        """
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price_czk REAL);
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, product_id INTEGER,
                             quantity INTEGER, order_date TEXT);
        """
    )
    products = [
        ("Notebook ThinkPad", "Počítače", 28990), ("Myš Logitech", "Příslušenství", 790),
        ("Monitor Dell 27", "Počítače", 6490), ("Klávesnice Keychron", "Příslušenství", 2490),
        ("Sluchátka Sony", "Audio", 5990), ("Reproduktor JBL", "Audio", 2190),
        ("Tablet Samsung", "Mobily", 9990), ("Telefon Pixel", "Mobily", 17990),
    ]
    con.executemany("INSERT INTO products(name,category,price_czk) VALUES (?,?,?)", products)
    cities = ["Praha", "Brno", "Ostrava", "Plzeň", "Olomouc"]
    names = ["Jan Novák", "Petra Svobodová", "Tomáš Dvořák", "Eva Černá", "Martin Procházka",
             "Lucie Kučerová", "Ondřej Veselý", "Klára Horáková"]
    con.executemany("INSERT INTO customers(name,city) VALUES (?,?)",
                    [(n, random.choice(cities)) for n in names])
    orders = [
        (random.randint(1, len(names)), random.randint(1, len(products)), random.randint(1, 3),
         f"2026-{random.randint(1, 10):02d}-{random.randint(1, 28):02d}")
        for _ in range(60)
    ]
    con.executemany(
        "INSERT INTO orders(customer_id,product_id,quantity,order_date) VALUES (?,?,?,?)", orders)
    con.commit()
    con.close()
    print(f"Databáze vytvořena: {DB}")


if __name__ == "__main__":
    main()

from sqlalchemy import create_engine, inspect, text

from models import Base

DATABASE_URL = "postgresql+psycopg://cafe_user:cafe_pass123@localhost:5433/cafe_db"

engine = create_engine(DATABASE_URL)

Base.metadata.create_all(engine)

with engine.connect() as conn:
    result = conn.execute(text("SELECT 1"))
    print(result.scalar())

print("Tables:", inspect(engine).get_table_names())
print("menu_items exists:", inspect(engine).has_table("menu_items"))



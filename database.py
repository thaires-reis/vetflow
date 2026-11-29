import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


@st.cache_resource
def get_engine():
    config = st.secrets["database"]

    url = URL.create(
        drivername="postgresql+psycopg2",
        username=config["username"],
        password=config["password"],
        host=config.get("host", "localhost"),
        port=config.get("port", 5432),
        database=config["database"],
    )

    return create_engine(url, pool_pre_ping=True)


def test_connection():
    with get_engine().connect() as connection:
        return connection.execute(text("SELECT 1")).scalar_one()

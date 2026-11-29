import os

from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


def _read_streamlit_secret(name):

    try:
        import streamlit as st
        return st.secrets.get(name)
    except FileNotFoundError:
        return None


def get_config_value(name):

    value = os.getenv(name)

    if isinstance(value, str) and value.strip():
        return value.strip()

    value = _read_streamlit_secret(name)

    if isinstance(value, str) and value.strip():
        return value.strip()

    return None

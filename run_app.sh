#!/bin/bash

# Start backend (assuming uvicorn main:app --host 0.0.0.0 --port 8000; adjust to your entrypoint)
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &

# Start frontend Streamlit
streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0 &

# Wait for processes
wait
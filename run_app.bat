@echo off
     set "USE_GPU=true"
     start /b python -m uvicorn main:app --host localhost --port 8000
     start /b streamlit run streamlit_app.py --server.port 8501 --server.address localhost
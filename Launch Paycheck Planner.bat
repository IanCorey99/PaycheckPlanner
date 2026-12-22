
@echo off
cd /d "%USERPROFILE%\Documents\paycheck planner"

call ".venv\Scripts\activate.bat"

python -m streamlit run app.py

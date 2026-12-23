@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python -m pip install --force-reinstall --no-cache-dir lxml
python -c "from lxml import etree; print('lxml:', etree.__version__)"
python python\09_make_report.py
pause

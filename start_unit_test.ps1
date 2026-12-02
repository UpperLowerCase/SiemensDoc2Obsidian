if (-not (Test-Path .venv)) { python -m venv .venv }; 
.\.venv\Scripts\Activate.ps1; 
pip install -r .\src\requirements.txt;
python -m unittest discover -s test -t .;
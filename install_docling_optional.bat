@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"
python -m pip install -r requirements-docling.txt
if errorlevel 1 goto failed
echo.
echo Docling installed. Download model artifacts manually with:
echo docling-tools models download --all --output-dir "models\docling"
echo Then configure LOKY_DOCUMENT_BACKEND=docling and LOKY_DOCLING_ARTIFACTS_PATH in .env.
echo Tesseract with Arabic and English language data is also required for OCR.
goto done
:failed
echo Docling installation failed. VEIO native document reading remains unchanged.
:done
pause

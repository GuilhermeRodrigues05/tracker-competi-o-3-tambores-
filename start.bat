@echo off
echo ========================================================
echo   Iniciando o Sistema Três Tambores (Modo Desenvolvedor)
echo ========================================================

REM Verifica se o ambiente virtual existe
if not exist "venv\Scripts\activate.bat" (
    echo [ERRO] O ambiente virtual nao foi encontrado.
    echo Por favor, crie o ambiente virtual e instale as dependencias.
    pause
    exit /b
)

REM Inicia o servidor Flask em uma nova janela ou em background e abre o navegador
echo [1/2] Ativando o ambiente virtual e iniciando o servidor Flask...

REM Usa o comando 'start' para abrir o navegador
echo [2/2] Abrindo os paineis no seu navegador padrao...
start http://localhost:5000/
start http://localhost:5000/operador

REM Chama o servidor localmente na mesma janela para podermos ver os logs
call .\venv\Scripts\activate.bat
python app.py

pause

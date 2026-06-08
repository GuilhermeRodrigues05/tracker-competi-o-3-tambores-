# Sistema de Cronometragem Três Tambores

Este é um sistema profissional completo de cronometragem para provas de Três Tambores (Barrel Racing) otimizado para Raspberry Pi 4 e desenvolvido em Python/Flask.

## Características

- Cronometragem com precisão de milissegundos utilizando `time.perf_counter()`.
- Interface rica e responsiva para Operador e TVs/Monitores externos.
- Conexão em tempo real sem latência utilizando WebSocket (Flask-SocketIO).
- Integração robusta via GPIO com a barreira infravermelha Intelbras IVA 5080 AT (com debouncing).
- Armazenamento em arquivos JSON, imune à corrupção com gravação atômica.
- Auto-recuperação após falhas ou quedas de energia.
- Exportação de Rankings para PDF, Excel (.xlsx) e CSV.

## Requisitos de Hardware

- Raspberry Pi 4 rodando Raspberry Pi OS
- Barreira Infravermelha Intelbras IVA 5080 AT
- Fonte 12V independente para a barreira
- O pino COM do relé da barreira ligado ao GND do Raspberry Pi.
- O pino NA (Normalmente Aberto) ligado ao **GPIO 17** (Pino 11 físico).

> Nota: O sistema NÃO alimenta a barreira. Utilize alimentação externa.

## Instalação

Copie os arquivos para o Raspberry Pi.
Na pasta do projeto, execute o script de instalação:
```bash
chmod +x scripts/install.sh
./scripts/install.sh
```

O script irá instalar as dependências, criar o virtualenv e configurar o Systemd para iniciar a aplicação automaticamente com o Raspberry.

## Desenvolvimento (Windows/Mac)

O sistema conta com uma Camada de Abstração de Hardware (MockSensor). Se o sistema detectar que não está rodando num Raspberry Pi, ele emula a barreira.
Você pode usar a interface do Operador e clicar em "Simular Passagem Sensor" para testar o cronômetro localmente.

```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Acesse no navegador: `http://localhost:5000`

## Rotas Principais

- `/` - Dashboard e Cronômetro (TV/Telão)
- `/operador` - Painel de Controle para Cadastro, Preparação e Penalidades.
- `/ranking` - Ranking em tempo real.

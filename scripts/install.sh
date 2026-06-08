#!/bin/bash
# Script de Instalação para Raspberry Pi OS

echo "Iniciando instalação do Sistema de Cronometragem Três Tambores..."

# Atualizar pacotes
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv git

# Diretório do projeto
PROJECT_DIR="/home/pi/tres-tambores"

if [ ! -d "$PROJECT_DIR" ]; then
    echo "O diretório $PROJECT_DIR não existe. Clonando ou movendo arquivos para lá."
    # Assumindo que este script está sendo rodado a partir da pasta raiz atual
    mkdir -p $PROJECT_DIR
    cp -r ../* $PROJECT_DIR/
fi

cd $PROJECT_DIR

# Criar ambiente virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt

# Configurar systemd
echo "Configurando serviço Systemd..."
sudo cp scripts/tres-tambores.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable tres-tambores.service
sudo systemctl start tres-tambores.service

echo "Instalação concluída! O sistema iniciará automaticamente no boot."
echo "Para verificar os logs: sudo journalctl -u tres-tambores -f"

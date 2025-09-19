#!/bin/bash

echo "🚀 Iniciando YouTube Video Extractor"

# Verificar se o ambiente virtual existe
if [ ! -d "venv" ]; then
    echo "❌ Ambiente virtual não encontrado. Execute setup.sh primeiro."
    exit 1
fi

# Ativar ambiente virtual
source venv/bin/activate

# Executar aplicação
python app.py

# YouTube Video Extractor MVP 🎥

Aplicação web completa para baixar e cortar vídeos do YouTube, desenvolvida com FastAPI + HTML/CSS/JavaScript.

## 📋 Funcionalidades

- ✅ **Download de vídeos do YouTube** via pytube
- ✅ **Interface web intuitiva** similar a ferramentas online populares  
- ✅ **Corte preciso de vídeos** com MoviePy
- ✅ **Preview do trecho** antes do download
- ✅ **Controles de tempo** interativos (+/- 1 segundo)
- ✅ **Informações do vídeo** (título, autor, duração, views)
- ✅ **Design responsivo** para desktop e mobile
- ✅ **Processamento assíncrono** para melhor performance

## 🛠️ Tecnologias

**Backend:**
- FastAPI (API REST)
- pytube (download YouTube)
- MoviePy (edição de vídeo) 
- uvicorn (servidor ASGI)

**Frontend:**
- HTML5 + CSS3 + JavaScript ES6
- Design responsivo com Flexbox/Grid
- Player iframe do YouTube integrado

## 🚀 Instalação e Execução

### Pré-requisitos
- Python 3.8+
- ffmpeg instalado no sistema

### Windows
```bash
# 1. Instalar ffmpeg (usando chocolatey)
choco install ffmpeg

# 2. Criar ambiente virtual
python -m venv venv
venv\Scripts\activate

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Executar aplicação
python app.py
```

### Linux/Mac
```bash
# 1. Instalar ffmpeg
# Ubuntu: sudo apt-get install ffmpeg
# Mac: brew install ffmpeg

# 2. Dar permissão e executar setup
chmod +x setup.sh run.sh
./setup.sh

# 3. Executar aplicação
./run.sh
```

### Acesso
Abra seu navegador em: **http://localhost:8000**

## 📁 Estrutura do Projeto

```
youtube_extractor/
├── app.py                 # Servidor FastAPI principal
├── requirements.txt       # Dependências Python
├── setup.sh              # Script de instalação (Linux/Mac)  
├── run.sh                # Script de execução (Linux/Mac)
├── templates/
│   └── index.html        # Interface web principal
├── static/
│   ├── style.css         # Estilos CSS
│   └── script.js         # JavaScript frontend
├── utils/
│   ├── __init__.py       # Package marker
│   └── video_processor.py # Lógica de processamento
├── downloads/            # Vídeos processados (output)
└── temp/                # Arquivos temporários
```

## 🎯 Como Usar

1. **Cole a URL** do vídeo do YouTube no campo de entrada
2. **Clique em "Start"** para carregar o vídeo
3. **Ajuste os tempos** de início e fim usando:
   - Botões "+/-" para incrementos de 1 segundo
   - Botões "start/end" para usar o tempo atual
   - Campos numéricos para entrada direta
4. **Preview** para visualizar o trecho (abre nova janela)
5. **Download** para processar e baixar o clip

## ⚙️ Endpoints da API

- `GET /` - Interface web principal
- `POST /api/load_video` - Carregar informações do vídeo
- `POST /api/cut_video` - Processar e retornar clip cortado
- `GET /api/health` - Status da API

## 🔧 Configurações

### Qualidade de vídeo
O sistema baixa automaticamente a melhor qualidade progressiva (vídeo+áudio) disponível.

### Limites
- Duração máxima: limitada pela duração do vídeo original
- Formato de saída: MP4 (H.264 + AAC)
- Processamento: assíncrono para não bloquear a interface

## 🐛 Troubleshooting

**Erro "ffmpeg not found":**
- Instale ffmpeg: `apt-get install ffmpeg` (Linux) ou `brew install ffmpeg` (Mac)
- Windows: baixe de https://ffmpeg.org/download.html

**Erro "pytube.exceptions.RegexMatchError":**
- pytube pode ter problemas com mudanças do YouTube
- Tente uma URL diferente ou atualize pytube: `pip install --upgrade pytube`

**Lentidão no processamento:**
- Normal para vídeos longos ou alta qualidade
- O progresso é mostrado na interface

## 📝 TODO / Melhorias Futuras

- [ ] Suporte a playlists
- [ ] Múltiplas qualidades de saída  
- [ ] Integração com YouTube API oficial
- [ ] Sistema de filas para processamento
- [ ] Suporte a legendas
- [ ] Histórico de downloads
- [ ] Autenticação de usuários

## 📄 Licença

MIT License - veja arquivo LICENSE para detalhes.

## 🤝 Contribuindo

1. Fork o projeto
2. Crie sua feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`) 
5. Abra um Pull Request

---

**Desenvolvido com ❤️ por [Seu Nome]**

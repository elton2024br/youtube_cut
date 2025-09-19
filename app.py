import os
import asyncio
import tempfile
from pathlib import Path
from typing import Dict, Any, List
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from utils.video_processor import VideoProcessor

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="YouTube Video Extractor", version="1.0.0")

# Configurar templates e arquivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Criar diretórios necessários
os.makedirs("downloads", exist_ok=True)
os.makedirs("temp", exist_ok=True)

class VideoRequest(BaseModel):
    url: str

class CutRequest(BaseModel):
    url: str
    start_time: float
    end_time: float
    resolution: str = "720p"
    aspect_ratio: str = "16:9"

class BatchCutRequest(BaseModel):
    videos: List[CutRequest]

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Página inicial"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/load_video")
async def load_video(request: VideoRequest):
    """Carregar informações do vídeo"""
    try:
        processor = VideoProcessor()
        video_info = await processor.get_video_info(request.url)
        return video_info
    except Exception as e:
        logger.error(f"Erro ao carregar vídeo: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/cut_video")
async def cut_video(request: CutRequest):
    """Cortar vídeo e retornar arquivo"""
    try:
        if request.end_time <= request.start_time:
            raise HTTPException(status_code=400, detail="Tempo final deve ser maior que o inicial")

        processor = VideoProcessor()
        output_file = await processor.cut_video(
            request.url, 
            request.start_time, 
            request.end_time,
            request.resolution,
            request.aspect_ratio
        )

        return FileResponse(
            output_file,
            media_type="video/mp4",
            filename=f"clip_{request.start_time}-{request.end_time}_{request.resolution}_{request.aspect_ratio.replace(':', 'x')}.mp4"
        )

    except Exception as e:
        logger.error(f"Erro ao cortar vídeo: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/batch_cut_video")
async def batch_cut_video(request: BatchCutRequest):
    """Processar múltiplos vídeos em paralelo"""
    try:
        if not request.videos:
            raise HTTPException(status_code=400, detail="Lista de vídeos não pode estar vazia")
        
        if len(request.videos) > 10:
            raise HTTPException(status_code=400, detail="Máximo de 10 vídeos por lote")
        
        processor = VideoProcessor()
        
        # Converter para formato do processador paralelo
        video_tasks = []
        for video in request.videos:
            if video.end_time <= video.start_time:
                raise HTTPException(status_code=400, detail="Tempo final deve ser maior que o inicial")
            
            video_tasks.append({
                'url': video.url,
                'start_time': video.start_time,
                'end_time': video.end_time,
                'resolution': video.resolution,
                'aspect_ratio': video.aspect_ratio
            })
        
        # Processar em paralelo
        results = await processor.parallel_processor.process_video_batch(video_tasks)
        
        # Preparar resposta
        response_data = {
            "total_videos": len(request.videos),
            "successful": 0,
            "failed": 0,
            "results": []
        }
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                response_data["failed"] += 1
                response_data["results"].append({
                    "index": i,
                    "success": False,
                    "error": str(result)
                })
            else:
                response_data["successful"] += 1
                response_data["results"].append({
                    "index": i,
                    "success": True,
                    "file_path": result
                })
        
        return response_data
        
    except Exception as e:
        logger.error(f"Erro no processamento em lote: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/cache_stats")
async def get_cache_stats():
    """Obter estatísticas do cache"""
    try:
        processor = VideoProcessor()
        cache = processor.cache
        
        total_size = sum(entry['size'] for entry in cache.metadata.values())
        total_videos = len(cache.metadata)
        
        return {
            "total_videos": total_videos,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "max_size_mb": round(cache.max_cache_size / (1024 * 1024), 2),
            "cache_usage_percent": round((total_size / cache.max_cache_size) * 100, 2)
        }
    except Exception as e:
        logger.error(f"Erro ao obter estatísticas do cache: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/clear_cache")
async def clear_cache():
    """Limpar cache de vídeos"""
    try:
        processor = VideoProcessor()
        cache = processor.cache
        
        # Remover todos os arquivos de cache
        for video_hash, entry in cache.metadata.items():
            cache_path = Path(entry['path'])
            if cache_path.exists():
                cache_path.unlink()
        
        # Limpar metadados
        cache.metadata = {}
        cache._save_metadata()
        
        return {"message": "Cache limpo com sucesso"}
    except Exception as e:
        logger.error(f"Erro ao limpar cache: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/health")
async def health_check():
    """Verificação de saúde da API"""
    return {"status": "healthy", "version": "1.0.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

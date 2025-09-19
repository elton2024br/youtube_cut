import os
import asyncio
import tempfile
import hashlib
import time
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
import json
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import threading

import yt_dlp
from moviepy.editor import VideoFileClip
import re

logger = logging.getLogger(__name__)

class VideoCache:
    """Sistema de cache inteligente para vídeos"""
    def __init__(self, cache_dir: Path = Path("cache")):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(exist_ok=True)
        self.metadata_file = cache_dir / "metadata.json"
        self.cache_ttl = 3600  # 1 hora
        self.max_cache_size = 5 * 1024 * 1024 * 1024  # 5GB
        self.metadata = self._load_metadata()
    
    def _load_metadata(self) -> Dict:
        """Carregar metadados do cache"""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_metadata(self):
        """Salvar metadados do cache"""
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2)
    
    def _get_video_hash(self, url: str, resolution: str, aspect_ratio: str) -> str:
        """Gerar hash único para o vídeo"""
        content = f"{url}_{resolution}_{aspect_ratio}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def get_cached_video(self, url: str, resolution: str, aspect_ratio: str) -> Optional[Path]:
        """Verificar se vídeo está em cache e ainda válido"""
        video_hash = self._get_video_hash(url, resolution, aspect_ratio)
        
        if video_hash not in self.metadata:
            return None
        
        cache_entry = self.metadata[video_hash]
        cache_path = Path(cache_entry['path'])
        
        # Verificar se arquivo existe e não expirou
        if not cache_path.exists():
            del self.metadata[video_hash]
            self._save_metadata()
            return None
        
        if time.time() - cache_entry['timestamp'] > self.cache_ttl:
            # Cache expirado
            cache_path.unlink()
            del self.metadata[video_hash]
            self._save_metadata()
            return None
        
        logger.info(f"Cache hit para vídeo: {video_hash}")
        return cache_path
    
    def cache_video(self, url: str, resolution: str, aspect_ratio: str, video_path: Path):
        """Adicionar vídeo ao cache"""
        video_hash = self._get_video_hash(url, resolution, aspect_ratio)
        cache_path = self.cache_dir / f"{video_hash}.mp4"
        
        # Copiar vídeo para cache
        import shutil
        shutil.copy2(video_path, cache_path)
        
        # Atualizar metadados
        self.metadata[video_hash] = {
            'path': str(cache_path),
            'timestamp': time.time(),
            'url': url,
            'resolution': resolution,
            'aspect_ratio': aspect_ratio,
            'size': cache_path.stat().st_size
        }
        
        self._save_metadata()
        self._cleanup_cache()
        logger.info(f"Vídeo adicionado ao cache: {video_hash}")
    
    def _cleanup_cache(self):
        """Limpar cache antigo se exceder tamanho máximo"""
        total_size = sum(entry['size'] for entry in self.metadata.values())
        
        if total_size > self.max_cache_size:
            # Ordenar por timestamp (mais antigos primeiro)
            sorted_entries = sorted(
                self.metadata.items(),
                key=lambda x: x[1]['timestamp']
            )
            
            # Remover entradas antigas até ficar dentro do limite
            for video_hash, entry in sorted_entries:
                if total_size <= self.max_cache_size * 0.8:  # 80% do limite
                    break
                
                cache_path = Path(entry['path'])
                if cache_path.exists():
                    cache_path.unlink()
                
                total_size -= entry['size']
                del self.metadata[video_hash]
            
            self._save_metadata()

class SmartCompression:
    """Sistema de compressão inteligente"""
    
    @staticmethod
    def get_optimal_settings(resolution: str, aspect_ratio: str, duration: float) -> Dict[str, Any]:
        """Calcular configurações otimizadas baseadas nos parâmetros"""
        
        # Mapear resoluções para altura
        resolution_map = {
            "480p": 480,
            "720p": 720,
            "1080p": 1080,
            "2K": 1440,
            "4K": 2160
        }
        
        height = resolution_map.get(resolution, 720)
        
        # Calcular bitrate baseado na resolução e duração
        base_bitrates = {
            480: 1000,
            720: 2500,
            1080: 5000,
            1440: 8000,
            2160: 15000
        }
        
        base_bitrate = base_bitrates.get(height, 2500)
        
        # Ajustar bitrate baseado na duração (vídeos curtos podem ter bitrate menor)
        if duration < 30:
            bitrate_multiplier = 0.8
        elif duration < 60:
            bitrate_multiplier = 0.9
        else:
            bitrate_multiplier = 1.0
        
        bitrate = int(base_bitrate * bitrate_multiplier)
        
        # Escolher preset baseado na duração
        if duration < 30:
            preset = "ultrafast"
        elif duration < 120:
            preset = "fast"
        else:
            preset = "medium"
        
        return {
            'codec': 'libx264',
            'bitrate': f"{bitrate}k",
            'preset': preset,
            'crf': 23 if height <= 720 else 25,
            'maxrate': f"{int(bitrate * 1.2)}k",
            'bufsize': f"{int(bitrate * 2)}k"
        }

class ParallelProcessor:
    """Sistema de processamento paralelo para múltiplos vídeos"""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.active_tasks = {}
        self.lock = threading.Lock()
    
    async def process_video_batch(self, video_tasks: List[Dict]) -> List[str]:
        """Processar múltiplos vídeos em paralelo"""
        loop = asyncio.get_event_loop()
        
        # Criar tasks para processamento paralelo
        tasks = []
        for i, task in enumerate(video_tasks):
            task_id = f"task_{i}_{int(time.time())}"
            self.active_tasks[task_id] = task
            
            # Criar task assíncrona
            future = loop.run_in_executor(
                self.executor,
                self._process_single_video,
                task_id,
                task
            )
            tasks.append(future)
        
        # Aguardar conclusão de todas as tasks
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Limpar tasks ativas
        with self.lock:
            for task_id in list(self.active_tasks.keys()):
                if task_id.startswith(f"task_{i}_"):
                    del self.active_tasks[task_id]
        
        return results
    
    def _process_single_video(self, task_id: str, task_data: Dict) -> str:
        """Processar um único vídeo (executa em thread)"""
        try:
            processor = VideoProcessor()
            
            # Atualizar status da task
            with self.lock:
                if task_id in self.active_tasks:
                    self.active_tasks[task_id]['status'] = 'processing'
            
            # Processar vídeo
            result = asyncio.run(processor.cut_video(
                task_data['url'],
                task_data['start_time'],
                task_data['end_time'],
                task_data.get('resolution', '720p'),
                task_data.get('aspect_ratio', '16:9')
            ))
            
            # Marcar como concluído
            with self.lock:
                if task_id in self.active_tasks:
                    self.active_tasks[task_id]['status'] = 'completed'
                    self.active_tasks[task_id]['result'] = result
            
            return result
            
        except Exception as e:
            logger.error(f"Erro ao processar task {task_id}: {str(e)}")
            with self.lock:
                if task_id in self.active_tasks:
                    self.active_tasks[task_id]['status'] = 'error'
                    self.active_tasks[task_id]['error'] = str(e)
            raise
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Obter status de uma task específica"""
        with self.lock:
            return self.active_tasks.get(task_id)
    
    def get_all_tasks_status(self) -> Dict[str, Dict]:
        """Obter status de todas as tasks ativas"""
        with self.lock:
            return self.active_tasks.copy()
    
    def shutdown(self):
        """Encerrar o executor"""
        self.executor.shutdown(wait=True)

class VideoProcessor:
    def __init__(self):
        self.temp_dir = Path("temp")
        self.downloads_dir = Path("downloads")
        self.cache = VideoCache()
        self.compression = SmartCompression()
        self.parallel_processor = ParallelProcessor()

    async def get_video_info(self, url: str) -> Dict[str, Any]:
        """Obter informações básicas do vídeo"""
        try:
            # Validar URL do YouTube
            if not self._is_valid_youtube_url(url):
                raise ValueError("URL do YouTube inválida")

            # Executar em thread para não bloquear
            loop = asyncio.get_event_loop()
            video_info = await loop.run_in_executor(None, self._fetch_video_info, url)

            return video_info

        except Exception as e:
            logger.error(f"Erro ao obter info do vídeo: {str(e)}")
            raise

    def _fetch_video_info(self, url: str) -> Dict[str, Any]:
        """Buscar informações do vídeo (executa em thread)"""
        try:
            # Configuração do yt-dlp com anti-detecção
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'referer': 'https://www.youtube.com/',
                'headers': {
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-us,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'Accept-Charset': 'ISO-8859-1,utf-8;q=0.7,*;q=0.7',
                    'Connection': 'keep-alive',
                },
                'sleep_interval': 1,
                'max_sleep_interval': 5,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                # Extrair informações do vídeo
                title = info.get('title', 'Título não disponível')
                duration = info.get('duration', 0)
                thumbnail = info.get('thumbnail', '')
                video_id = info.get('id', '')
                uploader = info.get('uploader', 'Autor desconhecido')
                view_count = info.get('view_count', 0)
                
                # Obter melhor qualidade disponível
                formats = info.get('formats', [])
                best_format = None
                for fmt in formats:
                    if fmt.get('ext') == 'mp4' and fmt.get('acodec') != 'none' and fmt.get('vcodec') != 'none':
                        if not best_format or fmt.get('height', 0) > best_format.get('height', 0):
                            best_format = fmt
                
                quality = best_format.get('format_note', 'unknown') if best_format else 'unknown'
                if not quality and best_format:
                    quality = f"{best_format.get('height', 'unknown')}p"

                return {
                    "title": title,
                    "duration": duration,
                    "thumbnail": thumbnail,
                    "video_id": video_id,
                    "author": uploader,
                    "views": view_count,
                    "quality": quality
                }

        except Exception as e:
            raise Exception(f"Erro ao processar vídeo do YouTube: {str(e)}")

    async def cut_video(self, url: str, start_time: float, end_time: float, resolution: str = "720p", aspect_ratio: str = "16:9") -> str:
        """Cortar vídeo e salvar arquivo com cache e compressão inteligente"""
        try:
            # 1. Verificar cache primeiro
            cached_video = self.cache.get_cached_video(url, resolution, aspect_ratio)
            
            if cached_video:
                logger.info("Usando vídeo do cache")
                # Se o vídeo está em cache, apenas cortar
                output_path = await self._cut_video_file(cached_video, start_time, end_time, resolution, aspect_ratio)
                return output_path
            
            # 2. Baixar vídeo se não estiver em cache
            video_path = await self._download_video(url)

            # 3. Cortar e processar vídeo
            output_path = await self._cut_video_file(video_path, start_time, end_time, resolution, aspect_ratio)

            # 4. Adicionar ao cache
            self.cache.cache_video(url, resolution, aspect_ratio, Path(output_path))

            # 5. Limpar arquivo temporário
            os.remove(video_path)

            return output_path

        except Exception as e:
            logger.error(f"Erro ao cortar vídeo: {str(e)}")
            raise

    async def _download_video(self, url: str) -> str:
        """Baixar vídeo para pasta temporária"""
        try:
            loop = asyncio.get_event_loop()
            video_path = await loop.run_in_executor(None, self._download_sync, url)
            return video_path

        except Exception as e:
            raise Exception(f"Erro no download: {str(e)}")

    def _download_sync(self, url: str) -> str:
        """Download síncrono do vídeo com fallback"""
        # Estratégias de download em ordem de prioridade
        strategies = [
            self._try_download_strategy_1,
            self._try_download_strategy_2,
            self._try_download_strategy_3,
        ]
        
        last_error = None
        for strategy in strategies:
            try:
                return strategy(url)
            except Exception as e:
                last_error = e
                logger.warning(f"Estratégia de download falhou: {str(e)}")
                continue
        
        raise Exception(f"Todas as estratégias de download falharam. Último erro: {str(last_error)}")
    
    def _try_download_strategy_1(self, url: str) -> str:
        """Estratégia 1: Download com configurações anti-detecção avançadas"""
        ydl_opts = {
            'format': 'best[ext=mp4]/best[height<=720]/best',
            'outtmpl': str(self.temp_dir / '%(title)s_%(id)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'referer': 'https://www.youtube.com/',
            'origin': 'https://www.youtube.com',
            'headers': {
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
                'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
                'Sec-Ch-Ua-Mobile': '?0',
                'Sec-Ch-Ua-Platform': '"Windows"',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Upgrade-Insecure-Requests': '1',
            },
            'sleep_interval': 1,
            'max_sleep_interval': 3,
            'retries': 5,
            'fragment_retries': 5,
            'extractor_retries': 3,
            'ignoreerrors': False,
            'no_check_certificate': True,
            'prefer_insecure': False,
        }
        return self._execute_download(url, ydl_opts)
    
    def _try_download_strategy_2(self, url: str) -> str:
        """Estratégia 2: Download com configurações móveis"""
        ydl_opts = {
            'format': 'worst[ext=mp4]/worst[height<=480]/worst',
            'outtmpl': str(self.temp_dir / '%(title)s_%(id)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'user_agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
            'referer': 'https://m.youtube.com/',
            'origin': 'https://m.youtube.com',
            'headers': {
                'Accept': '*/*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Sec-Fetch-Dest': 'empty',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'same-origin',
            },
            'sleep_interval': 2,
            'max_sleep_interval': 8,
            'retries': 3,
            'fragment_retries': 3,
            'extractor_retries': 2,
        }
        return self._execute_download(url, ydl_opts)
    
    def _try_download_strategy_3(self, url: str) -> str:
        """Estratégia 3: Download com configurações de fallback"""
        ydl_opts = {
            'format': 'best[height<=360]/best',
            'outtmpl': str(self.temp_dir / '%(title)s_%(id)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'writethumbnail': False,
            'writeinfojson': False,
            'writesubtitles': False,
            'writeautomaticsub': False,
            'user_agent': 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)',
            'referer': 'https://www.google.com/',
            'sleep_interval': 3,
            'max_sleep_interval': 10,
            'retries': 2,
            'fragment_retries': 2,
            'extractor_retries': 1,
            'ignoreerrors': True,
        }
        return self._execute_download(url, ydl_opts)
    
    def _execute_download(self, url: str, ydl_opts: dict) -> str:
        """Executar download com configurações específicas"""
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extrair informações primeiro
            info = ydl.extract_info(url, download=False)
            video_id = info.get('id', 'unknown')
            title = info.get('title', 'video')
            
            # Criar nome seguro do arquivo
            safe_title = re.sub(r'[^\w\s-]', '', title)[:50]
            filename = f"{safe_title}_{video_id}.mp4"
            filepath = self.temp_dir / filename
            
            # Atualizar configuração com nome específico
            ydl_opts['outtmpl'] = str(filepath.with_suffix('.%(ext)s'))
            
            # Fazer download
            with yt_dlp.YoutubeDL(ydl_opts) as ydl_download:
                ydl_download.download([url])
            
            # Verificar se o arquivo foi baixado
            if not filepath.exists():
                # Procurar por arquivos com extensões diferentes
                for ext in ['mp4', 'webm', 'mkv', 'm4a']:
                    alt_file = filepath.with_suffix(f'.{ext}')
                    if alt_file.exists():
                        return str(alt_file)
                raise Exception("Arquivo de vídeo não foi baixado")
            
            return str(filepath)

    async def _cut_video_file(self, video_path: str, start_time: float, end_time: float, resolution: str = "720p", aspect_ratio: str = "16:9") -> str:
        """Cortar arquivo de vídeo usando MoviePy com opções de resolução e aspect ratio"""
        try:
            loop = asyncio.get_event_loop()
            output_path = await loop.run_in_executor(
                None, self._cut_sync, video_path, start_time, end_time, resolution, aspect_ratio
            )
            return output_path

        except Exception as e:
            raise Exception(f"Erro no corte: {str(e)}")

    def _cut_sync(self, video_path: str, start_time: float, end_time: float, resolution: str = "720p", aspect_ratio: str = "16:9") -> str:
        """Corte síncrono do vídeo com compressão inteligente"""
        try:
            # Carregar vídeo
            video = VideoFileClip(video_path)

            # Verificar limites
            if end_time > video.duration:
                end_time = video.duration

            # Cortar
            clip = video.subclip(start_time, end_time)

            # Aplicar aspect ratio
            clip = self._apply_aspect_ratio(clip, aspect_ratio)

            # Aplicar resolução
            clip = self._apply_resolution(clip, resolution)

            # Nome do arquivo de saída
            output_filename = f"clip_{int(start_time)}-{int(end_time)}_{resolution}_{aspect_ratio.replace(':', 'x')}_{Path(video_path).stem}.mp4"
            output_path = self.downloads_dir / output_filename

            # Obter configurações de compressão otimizadas
            duration = end_time - start_time
            compression_settings = self.compression.get_optimal_settings(resolution, aspect_ratio, duration)

            # Renderizar com configurações otimizadas
            clip.write_videofile(
                str(output_path),
                codec=compression_settings['codec'],
                bitrate=compression_settings['bitrate'],
                preset=compression_settings['preset'],
                audio_codec='aac',
                temp_audiofile='temp-audio.m4a',
                remove_temp=True,
                logger=None,  # Suprimir logs do moviepy
                ffmpeg_params=[
                    '-crf', str(compression_settings['crf']),
                    '-maxrate', compression_settings['maxrate'],
                    '-bufsize', compression_settings['bufsize']
                ]
            )

            # Limpar recursos
            video.close()
            clip.close()

            logger.info(f"Vídeo processado com compressão otimizada: {output_path}")
            return str(output_path)

        except Exception as e:
            raise Exception(f"Erro no processamento: {str(e)}")

    def _apply_aspect_ratio(self, clip, aspect_ratio: str):
        """Aplicar proporção de tela ao vídeo"""
        try:
            # Calcular dimensões baseadas no aspect ratio
            aspect_ratios = {
                "16:9": (16, 9),
                "9:16": (9, 16),
                "1:1": (1, 1),
                "4:5": (4, 5),
                "21:9": (21, 9)
            }
            
            if aspect_ratio not in aspect_ratios:
                return clip
                
            target_w, target_h = aspect_ratios[aspect_ratio]
            current_w, current_h = clip.size
            current_ratio = current_w / current_h
            target_ratio = target_w / target_h
            
            # Se o aspect ratio já está correto, retornar o clip
            if abs(current_ratio - target_ratio) < 0.01:
                return clip
            
            # Calcular novas dimensões mantendo a maior dimensão possível
            if current_ratio > target_ratio:
                # Vídeo é mais largo que o target - ajustar largura
                new_w = int(current_h * target_ratio)
                new_h = current_h
            else:
                # Vídeo é mais alto que o target - ajustar altura
                new_w = current_w
                new_h = int(current_w / target_ratio)
            
            # Redimensionar e centralizar
            clip = clip.resize((new_w, new_h))
            
            # Se necessário, adicionar padding para atingir o aspect ratio exato
            if new_w != int(new_h * target_ratio):
                final_w = int(new_h * target_ratio)
                if final_w > new_w:
                    # Adicionar padding horizontal
                    clip = clip.margin(left=(final_w - new_w) // 2, right=(final_w - new_w) // 2, color=(0, 0, 0))
                else:
                    # Adicionar padding vertical
                    final_h = int(new_w / target_ratio)
                    clip = clip.margin(top=(final_h - new_h) // 2, bottom=(final_h - new_h) // 2, color=(0, 0, 0))
            
            return clip
            
        except Exception as e:
            logger.warning(f"Erro ao aplicar aspect ratio {aspect_ratio}: {str(e)}")
            return clip

    def _apply_resolution(self, clip, resolution: str):
        """Aplicar resolução ao vídeo"""
        try:
            # Mapear resoluções para altura
            resolutions = {
                "480p": 480,
                "720p": 720,
                "1080p": 1080,
                "2K": 1440,
                "4K": 2160
            }
            
            if resolution not in resolutions:
                return clip
                
            target_height = resolutions[resolution]
            current_w, current_h = clip.size
            
            # Se a resolução atual já é maior ou igual à target, manter
            if current_h >= target_height:
                return clip
            
            # Calcular nova largura mantendo o aspect ratio
            new_w = int(current_w * target_height / current_h)
            new_h = target_height
            
            # Redimensionar
            clip = clip.resize((new_w, new_h))
            
            return clip
            
        except Exception as e:
            logger.warning(f"Erro ao aplicar resolução {resolution}: {str(e)}")
            return clip

    def _is_valid_youtube_url(self, url: str) -> bool:
        """Validar se é uma URL válida do YouTube"""
        youtube_patterns = [
            r'https?://(?:www\.)?youtube\.com/watch\?v=([\w-]+)',
            r'https?://(?:www\.)?youtu\.be/([\w-]+)',
            r'https?://(?:www\.)?youtube\.com/embed/([\w-]+)',
        ]

        return any(re.match(pattern, url) for pattern in youtube_patterns)

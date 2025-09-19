class YouTubeExtractor {
    constructor() {
        this.videoData = null;
        this.currentTime = 0;
        this.initializeElements();
        this.attachEventListeners();
    }

    initializeElements() {
        // Input elements
        this.videoUrlInput = document.getElementById('videoUrl');
        this.startBtn = document.getElementById('startBtn');
        this.startTimeInput = document.getElementById('startTime');
        this.endTimeInput = document.getElementById('endTime');

        // Control buttons
        this.prevBtn = document.getElementById('prevBtn');
        this.nextBtn = document.getElementById('nextBtn');
        this.setStartBtn = document.getElementById('setStartBtn');
        this.setEndBtn = document.getElementById('setEndBtn');
        this.previewBtn = document.getElementById('previewBtn');
        this.downloadBtn = document.getElementById('downloadBtn');
        this.tryAgainBtn = document.getElementById('tryAgainBtn');

        // Download options
        this.resolutionSelect = document.getElementById('resolutionSelect');
        this.aspectRatioSelect = document.getElementById('aspectRatioSelect');
        this.optionsPreview = document.getElementById('optionsPreview');

        // Progress elements
        this.progressFill = document.getElementById('progressFill');
        this.progressText = document.getElementById('progressText');
        this.progressDetails = document.getElementById('progressDetails');
        
        // Cache elements
        this.viewCacheStats = document.getElementById('viewCacheStats');
        this.clearCache = document.getElementById('clearCache');
        this.cacheStats = document.getElementById('cacheStats');
        this.cacheVideosCount = document.getElementById('cacheVideosCount');
        this.cacheSize = document.getElementById('cacheSize');
        this.cacheUsageBar = document.getElementById('cacheUsageBar');
        this.cacheUsagePercent = document.getElementById('cacheUsagePercent');

        // Display elements
        this.playerSection = document.getElementById('playerSection');
        this.loadingSection = document.getElementById('loadingSection');
        this.errorSection = document.getElementById('errorSection');
        this.currentTimeDisplay = document.getElementById('currentTime');
        this.clipDurationDisplay = document.getElementById('clipDuration');
        this.videoTitle = document.getElementById('videoTitle');
        this.videoMeta = document.getElementById('videoMeta');
        this.youtubePlayer = document.getElementById('youtubePlayer');
        this.errorText = document.getElementById('errorText');
        this.loadingText = document.getElementById('loadingText');
    }

    attachEventListeners() {
        // Main actions
        this.startBtn.addEventListener('click', () => this.loadVideo());
        this.downloadBtn.addEventListener('click', () => this.downloadClip());
        this.previewBtn.addEventListener('click', () => this.previewClip());
        this.tryAgainBtn.addEventListener('click', () => this.resetInterface());

        // Time controls
        this.prevBtn.addEventListener('click', () => this.adjustTime(-1));
        this.nextBtn.addEventListener('click', () => this.adjustTime(1));
        this.setStartBtn.addEventListener('click', () => this.setStartTime());
        this.setEndBtn.addEventListener('click', () => this.setEndTime());

        // Input changes
        this.startTimeInput.addEventListener('input', () => this.updateDuration());
        this.endTimeInput.addEventListener('input', () => this.updateDuration());
        this.videoUrlInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.loadVideo();
        });

        // Download options changes
        this.resolutionSelect.addEventListener('change', () => this.updateOptionsPreview());
        this.aspectRatioSelect.addEventListener('change', () => this.updateOptionsPreview());
        
        // Cache event listeners
        this.viewCacheStats.addEventListener('click', () => this.loadCacheStats());
        this.clearCache.addEventListener('click', () => this.clearCacheData());

        // Simulate player time updates (em um caso real, seria integrado com a API do YouTube)
        setInterval(() => this.simulateTimeUpdate(), 1000);
    }

    async loadVideo() {
        const url = this.videoUrlInput.value.trim();

        if (!url) {
            this.showError('Por favor, insira uma URL do YouTube');
            return;
        }

        if (!this.isValidYouTubeUrl(url)) {
            this.showError('URL do YouTube inválida');
            return;
        }

        this.showLoading('Carregando informações do vídeo...');

        try {
            const response = await fetch('/api/load_video', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ url: url })
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Erro ao carregar vídeo');
            }

            this.videoData = await response.json();
            this.displayVideo();

        } catch (error) {
            console.error('Erro:', error);
            this.showError(error.message || 'Erro ao carregar o vídeo');
        }
    }

    displayVideo() {
        // Update video info
        this.videoTitle.textContent = this.videoData.title;
        this.videoMeta.textContent = `${this.videoData.author} • ${this.formatDuration(this.videoData.duration)} • ${this.formatViews(this.videoData.views)} views`;

        // Set iframe source
        const videoId = this.videoData.video_id;
        this.youtubePlayer.src = `https://www.youtube.com/embed/${videoId}?enablejsapi=1`;

        // Initialize time inputs
        this.endTimeInput.max = this.videoData.duration;
        this.endTimeInput.value = Math.min(30, this.videoData.duration); // Default 30s or video duration
        this.startTimeInput.max = this.videoData.duration;

        this.updateDuration();
        this.hideAllSections();
        this.playerSection.style.display = 'block';
        this.playerSection.classList.add('fade-in');
    }

    simulateTimeUpdate() {
        // Em uma implementação real, isso seria sincronizado com o player do YouTube
        if (this.videoData && this.playerSection.style.display !== 'none') {
            this.currentTime = Math.min(this.currentTime + 1, this.videoData.duration);
            this.currentTimeDisplay.textContent = this.currentTime.toFixed(1);
        }
    }

    adjustTime(delta) {
        if (!this.videoData) return;

        this.currentTime = Math.max(0, Math.min(this.currentTime + delta, this.videoData.duration));
        this.currentTimeDisplay.textContent = this.currentTime.toFixed(1);
    }

    setStartTime() {
        this.startTimeInput.value = this.currentTime.toFixed(1);
        this.updateDuration();
    }

    setEndTime() {
        this.endTimeInput.value = this.currentTime.toFixed(1);
        this.updateDuration();
    }

    updateDuration() {
        const start = parseFloat(this.startTimeInput.value) || 0;
        const end = parseFloat(this.endTimeInput.value) || 0;
        const duration = Math.max(0, end - start);

        this.clipDurationDisplay.textContent = duration.toFixed(1);

        // Enable/disable buttons based on valid duration
        const isValidDuration = duration > 0 && start < end;
        this.previewBtn.disabled = !isValidDuration;
        this.downloadBtn.disabled = !isValidDuration;
    }

    updateOptionsPreview() {
        const resolution = this.resolutionSelect.value;
        const aspectRatio = this.aspectRatioSelect.value;
        this.optionsPreview.textContent = `Resolução: ${resolution} • Proporção: ${aspectRatio}`;
    }

    getDownloadOptions() {
        return {
            resolution: this.resolutionSelect.value,
            aspectRatio: this.aspectRatioSelect.value
        };
    }

    previewClip() {
        const start = parseFloat(this.startTimeInput.value) || 0;
        const end = parseFloat(this.endTimeInput.value) || 0;
        const videoId = this.videoData.video_id;

        // Open preview in new window
        const previewUrl = `https://www.youtube.com/embed/${videoId}?start=${Math.floor(start)}&end=${Math.floor(end)}&autoplay=1`;
        window.open(previewUrl, 'preview', 'width=800,height=600');
    }

    async downloadClip() {
        const url = this.videoUrlInput.value.trim();
        const startTime = parseFloat(this.startTimeInput.value) || 0;
        const endTime = parseFloat(this.endTimeInput.value) || 0;
        const downloadOptions = this.getDownloadOptions();

        if (startTime >= endTime) {
            this.showError('Tempo de início deve ser menor que o tempo final');
            return;
        }

        this.showLoading('Processando e cortando vídeo... Isso pode levar alguns minutos.');

        try {
            // Simular progresso real baseado nas etapas
            this.simulateProgress();

            const response = await fetch('/api/cut_video', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    url: url,
                    start_time: startTime,
                    end_time: endTime,
                    resolution: downloadOptions.resolution,
                    aspect_ratio: downloadOptions.aspectRatio
                })
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Erro ao processar vídeo');
            }

            // Create download link
            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = `clip_${startTime}-${endTime}_${downloadOptions.resolution}_${downloadOptions.aspectRatio.replace(':', 'x')}.mp4`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(downloadUrl);
            document.body.removeChild(a);

            this.hideAllSections();
            this.playerSection.style.display = 'block';

            // Show success message
            alert('Download concluído com sucesso!');

        } catch (error) {
            console.error('Erro no download:', error);
            this.showError(error.message || 'Erro ao fazer download do vídeo');
        }
    }

    simulateProgress() {
        // Etapa 1: Baixando vídeo (0-40%)
        this.setStepActive(1);
        this.updateProgress(5, 'Conectando ao YouTube...');
        
        setTimeout(() => {
            this.updateProgress(15, 'Extraindo informações do vídeo...');
        }, 1000);
        
        setTimeout(() => {
            this.updateProgress(25, 'Iniciando download...');
        }, 2000);
        
        setTimeout(() => {
            this.updateProgress(40, 'Download em progresso...');
            this.setStepCompleted(1);
        }, 3000);

        // Etapa 2: Cortando vídeo (40-70%)
        setTimeout(() => {
            this.setStepActive(2);
            this.updateProgress(45, 'Carregando vídeo...');
        }, 4000);
        
        setTimeout(() => {
            this.updateProgress(55, 'Aplicando corte temporal...');
        }, 5000);
        
        setTimeout(() => {
            this.updateProgress(70, 'Corte concluído');
            this.setStepCompleted(2);
        }, 6000);

        // Etapa 3: Aplicando efeitos (70-90%)
        setTimeout(() => {
            this.setStepActive(3);
            this.updateProgress(75, 'Aplicando resolução...');
        }, 7000);
        
        setTimeout(() => {
            this.updateProgress(80, 'Ajustando proporção de tela...');
        }, 8000);
        
        setTimeout(() => {
            this.updateProgress(90, 'Otimizando qualidade...');
            this.setStepCompleted(3);
        }, 9000);

        // Etapa 4: Finalizando (90-100%)
        setTimeout(() => {
            this.setStepActive(4);
            this.updateProgress(95, 'Renderizando vídeo final...');
        }, 10000);
        
        setTimeout(() => {
            this.updateProgress(100, 'Processamento concluído!');
            this.setStepCompleted(4);
        }, 11000);
    }

    showLoading(text) {
        this.loadingText.textContent = text;
        this.hideAllSections();
        this.loadingSection.style.display = 'block';
        this.resetProgress();
    }

    resetProgress() {
        this.updateProgress(0, 'Iniciando...');
        this.resetSteps();
    }

    updateProgress(percentage, details) {
        this.progressFill.style.width = `${percentage}%`;
        this.progressText.textContent = `${Math.round(percentage)}%`;
        this.progressDetails.textContent = details;
    }

    resetSteps() {
        for (let i = 1; i <= 4; i++) {
            const step = document.getElementById(`step${i}`);
            step.classList.remove('active', 'completed');
        }
    }

    setStepActive(stepNumber) {
        this.resetSteps();
        for (let i = 1; i <= stepNumber; i++) {
            const step = document.getElementById(`step${i}`);
            if (i < stepNumber) {
                step.classList.add('completed');
            } else {
                step.classList.add('active');
            }
        }
    }

    setStepCompleted(stepNumber) {
        const step = document.getElementById(`step${stepNumber}`);
        step.classList.remove('active');
        step.classList.add('completed');
    }

    showError(message) {
        this.errorText.textContent = message;
        this.hideAllSections();
        this.errorSection.style.display = 'block';
    }

    hideAllSections() {
        this.playerSection.style.display = 'none';
        this.loadingSection.style.display = 'none';
        this.errorSection.style.display = 'none';
    }

    resetInterface() {
        this.hideAllSections();
        this.videoUrlInput.value = '';
        this.videoData = null;
        this.currentTime = 0;
    }

    isValidYouTubeUrl(url) {
        const patterns = [
            /https?:\/\/(?:www\.)?youtube\.com\/watch\?v=([\w-]+)/,
            /https?:\/\/(?:www\.)?youtu\.be\/([\w-]+)/,
            /https?:\/\/(?:www\.)?youtube\.com\/embed\/([\w-]+)/
        ];
        return patterns.some(pattern => pattern.test(url));
    }

    formatDuration(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;

        if (hours > 0) {
            return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
        }
        return `${minutes}:${secs.toString().padStart(2, '0')}`;
    }

    formatViews(views) {
        if (views >= 1000000) {
            return `${(views / 1000000).toFixed(1)}M`;
        } else if (views >= 1000) {
            return `${(views / 1000).toFixed(1)}K`;
        }
        return views.toLocaleString();
    }

    // Cache Management Methods
    async loadCacheStats() {
        try {
            const response = await fetch('/api/cache_stats');
            const stats = await response.json();
            
            this.cacheVideosCount.textContent = stats.total_videos;
            this.cacheSize.textContent = `${stats.total_size_mb} MB`;
            this.cacheUsagePercent.textContent = `${stats.cache_usage_percent}%`;
            this.cacheUsageBar.style.width = `${stats.cache_usage_percent}%`;
            
            this.cacheStats.style.display = 'block';
        } catch (error) {
            console.error('Erro ao carregar estatísticas do cache:', error);
            this.showError('Erro ao carregar estatísticas do cache');
        }
    }

    async clearCacheData() {
        if (!confirm('Tem certeza que deseja limpar o cache? Esta ação não pode ser desfeita.')) {
            return;
        }

        try {
            const response = await fetch('/api/clear_cache', {
                method: 'DELETE'
            });
            
            if (response.ok) {
                this.showSuccess('Cache limpo com sucesso!');
                this.loadCacheStats(); // Recarregar estatísticas
            } else {
                throw new Error('Erro ao limpar cache');
            }
        } catch (error) {
            console.error('Erro ao limpar cache:', error);
            this.showError('Erro ao limpar cache');
        }
    }

    showSuccess(message) {
        // Criar notificação de sucesso
        const notification = document.createElement('div');
        notification.className = 'notification success';
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: #10b981;
            color: white;
            padding: 12px 20px;
            border-radius: 8px;
            z-index: 1000;
            animation: slideIn 0.3s ease;
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new YouTubeExtractor();
});
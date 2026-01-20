import time
import uuid
import requests
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Aula API Assíncrona", description="Demo de Sync vs Async vs Polling")

# --- BANCO DE DADOS EM MEMÓRIA ---
# Simula a persistência de dados. Ex: {'id-123': 'processing', 'id-456': 'completed'}
jobs_db = {}

# --- MODELOS DE DADOS ---
class VideoRequest(BaseModel):
    video_id: str = None  # Opcional (se não vier, geramos um UUID)
    webhook_url: str = None  # Opcional (usado apenas na estratégia de Webhook)

# --- FUNÇÃO DE PROCESSAMENTO (O "Motor" da Aplicação) ---
def processar_video_fake(job_id: str, webhook_url: str = None):
    """
    Simula uma tarefa pesada (ex: IA, Transcodificação, Relatório).
    """
    print(f"\n[JOB {job_id}] 🔨 Iniciando processamento pesado (10s)...")
    
    # 1. Simula o tempo de processamento
    time.sleep(10)
    
    # 2. Atualiza o status no "Banco de Dados" (Fundamental para o POLLING)
    jobs_db[job_id] = "completed"
    print(f"[JOB {job_id}] ✅ Finalizado! Status salvo no banco.")

    # 3. Se tiver URL, envia notificação (Fundamental para o WEBHOOK)
    if webhook_url:
        print(f"[JOB {job_id}] 📡 Enviando Webhook para {webhook_url}...")
        try:
            payload = {
                "event": "video.completed",
                "data": {
                    "job_id": job_id,
                    "status": "success",
                    "download_url": f"http://meusite.com/videos/{job_id}.mp4"
                }
            }
            # Envia o POST para o cliente
            requests.post(webhook_url, json=payload, timeout=5)
            print(f"[JOB {job_id}] 🚀 Webhook enviado com sucesso!")
        except Exception as e:
            print(f"[JOB {job_id}] ❌ Falha ao enviar webhook: {e}")

# ==============================================================================
# ESTRATÉGIA 1: SÍNCRONA (Blocking)
# O cliente fica preso esperando a resposta.
# ==============================================================================
@app.post("/upload-sync")
def upload_sync(req: VideoRequest):
    job_id = req.video_id or str(uuid.uuid4())
    
    print(f"[SYNC] ⏳ Cliente conectado e esperando processamento do ID {job_id}...")
    
    # O servidor processa tudo AGORA, travando a resposta HTTP
    processar_video_fake(job_id, None)
    
    print(f"[SYNC] 📤 Respondendo ao cliente.")
    return {
        "message": "Processamento concluído com sucesso!",
        "job_id": job_id,
        "status": "completed"
    }

# ==============================================================================
# ESTRATÉGIA 2: ASSÍNCRONA VIA WEBHOOK (Push)
# O cliente envia, recebe um OK imediato e é avisado depois numa URL externa.
# ==============================================================================
@app.post("/upload-async")
def upload_async(req: VideoRequest, background_tasks: BackgroundTasks):
    if not req.webhook_url:
        raise HTTPException(status_code=400, detail="Para usar Webhook, informe a 'webhook_url'.")
        
    job_id = req.video_id or str(uuid.uuid4())
    
    print(f"[ASYNC] 📩 Pedido recebido. Liberando cliente imediatamente.")
    
    # Agendamos a tarefa para rodar em background DEPOIS de responder ao cliente
    background_tasks.add_task(processar_video_fake, job_id, req.webhook_url)
    
    # Resposta imediata (HTTP 202 Accepted)
    return {
        "message": "Recebido! Processaremos em background e avisaremos via Webhook.",
        "job_id": job_id,
        "status": "pending"
    }

# ==============================================================================
# ESTRATÉGIA 3: ASSÍNCRONA VIA POLLING (Pull)
# O cliente inicia a tarefa e fica perguntando "já acabou?" em outra rota.
# ==============================================================================
@app.post("/upload-polling")
def start_polling(req: VideoRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4()) # Geramos ID automático
    
    # Define estado inicial
    jobs_db[job_id] = "processing"
    
    # Inicia processamento sem travar (igual ao Async, mas sem URL de webhook)
    background_tasks.add_task(processar_video_fake, job_id)
    
    return {
        "message": "Processamento iniciado.",
        "job_id": job_id,
        "check_status_url": f"/status/{job_id}",
        "hint": "Faça requisições GET na URL acima para verificar o progresso."
    }

@app.get("/status/{job_id}")
def check_status(job_id: str):
    status = jobs_db.get(job_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Job não encontrado.")
    
    if status == "processing":
        return {"job_id": job_id, "status": "processing", "message": "Ainda trabalhando..."}
    
    return {
        "job_id": job_id, 
        "status": "completed", 
        "download_url": f"http://meusite.com/videos/{job_id}.mp4"
    }
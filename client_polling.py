import time
import requests
import sys

# Configuração
BASE_URL = "http://localhost:8000"

def main():
    print("\n=== 🕵️  CLIENTE DE POLLING (Sondagem) ===")
    print("Objetivo: Simular um sistema ansioso que pergunta 'já acabou?' repetidamente.\n")

    # ---------------------------------------------------------
    # PASSO 1: Solicitar o início do processamento (POST)
    # ---------------------------------------------------------
    print(f"1. Enviando solicitação para: {BASE_URL}/upload-polling")
    
    try:
        # Enviamos um corpo JSON simples, pois o servidor espera o modelo VideoRequest
        payload = {"video_id": "demo_polling_cliente"}
        response = requests.post(f"{BASE_URL}/upload-polling", json=payload)
        
        # Verifica se deu erro na conexão inicial
        if response.status_code != 200:
            print(f"❌ Erro ao iniciar: {response.text}")
            return

        data = response.json()
        job_id = data['job_id']
        # O servidor nos diz onde consultar o status. Isso é uma boa prática!
        status_url_path = data['check_status_url'] 
        
        print(f"✅ Pedido aceito! Protocolo (Job ID): {job_id}")
        print(f"🔗 URL de monitoramento fornecida: {status_url_path}")
        print("------------------------------------------------")
        
    except requests.exceptions.ConnectionError:
        print("❌ Erro Crítico: Não foi possível conectar. Verifique:")
        print("   1. O arquivo main.py está rodando?")
        print("   2. A porta é a 8000?")
        return

    # ---------------------------------------------------------
    # PASSO 2: O Loop da Ansiedade (Polling)
    # ---------------------------------------------------------
    tentativas = 0
    start_time = time.time()
    
    while True:
        tentativas += 1
        elapsed = round(time.time() - start_time, 1)
        
        # Pergunta para a API: "E aí, acabou?"
        # Montamos a URL completa usando o caminho que o servidor devolveu
        full_status_url = f"{BASE_URL}{status_url_path}"
        
        print(f"[{elapsed}s] Tentativa #{tentativas}: Consultando API... ", end="")
        sys.stdout.flush() # Garante que o texto apareça na hora no terminal
        
        try:
            status_res = requests.get(full_status_url)
            
            if status_res.status_code == 404:
                print("❌ Erro: Job não encontrado no servidor.")
                break

            status_data = status_res.json()
            status = status_data.get("status")
            
            if status == "completed":
                print("🎉 PRONTO!")
                print("------------------------------------------------")
                print(f"✅ STATUS FINAL: {status}")
                print(f"📥 URL do Resultado: {status_data.get('download_url')}")
                print(f"📊 Custo da Operação: {tentativas} requisições HTTP realizadas.")
                print("   (Se fosse Webhook, seria apenas 1 requisição de volta)")
                break
            
            elif status == "processing":
                print("⏳ Processando...")
                # Backoff: Espera 2 segundos antes de perguntar de novo
                # Se não esperar, bombardeamos o servidor (o que seria um ataque DoS sem querer)
                time.sleep(2)
                
            else:
                print(f"❓ Status desconhecido: {status}")
                break
                
        except Exception as e:
            print(f"\n❌ Erro durante a verificação: {e}")
            break

if __name__ == "__main__":
    main()
    
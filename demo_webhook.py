#!/usr/bin/env python3
"""
Demonstração do sistema de webhooks para Cursor Background Agents
"""

import requests
import json
import time
import threading
from webhook_config import print_webhook_info

def simulate_webhook_reception():
    """Simula a recepção de um webhook do Cursor"""
    
    print("🎯 DEMONSTRAÇÃO DO SISTEMA DE WEBHOOKS")
    print("=" * 60)
    
    # Mostrar informações de configuração
    print_webhook_info()
    
    print("\n📋 CENÁRIO DE TESTE:")
    print("1. Usuário faz uma pergunta sobre um repositório")
    print("2. Agente é criado com webhook configurado")
    print("3. Cursor processa em background")
    print("4. Quando termina, Cursor envia webhook")
    print("5. Sistema atualiza interface em tempo real")
    
    print("\n🚀 INICIANDO TESTE...")
    
    # Simular criação de agente
    print("\n1️⃣ Criando agente...")
    agent_data = {
        "repository_id": "https://github.com/test/repo",
        "question": "Como funciona este repositório?",
        "user_id": "demo_user"
    }
    
    try:
        response = requests.post(
            "http://localhost:5000/api/ask",
            json=agent_data,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            agent_id = data.get('agent_id')
            print(f"✅ Agente criado: {agent_id}")
            print(f"   Status: {data.get('status')}")
            print(f"   Resposta: {data.get('response', 'Processando...')}")
            
            # Simular webhook após 3 segundos
            print("\n2️⃣ Simulando processamento...")
            time.sleep(3)
            
            print("\n3️⃣ Enviando webhook de conclusão...")
            simulate_webhook_finished(agent_id)
            
        else:
            print(f"❌ Erro ao criar agente: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro de conexão: {e}")
        print("Certifique-se de que o servidor Flask está rodando em localhost:5000")

def simulate_webhook_finished(agent_id):
    """Simula o webhook de conclusão do agente"""
    
    webhook_payload = {
        "event": "statusChange",
        "timestamp": "2024-01-15T10:30:00Z",
        "id": agent_id,
        "status": "FINISHED",
        "source": {
            "repository": "https://github.com/test/repo",
            "ref": "main"
        },
        "target": {
            "url": f"https://cursor.com/agents?id={agent_id}",
            "branchName": "cursor/demo-branch",
            "prUrl": "https://github.com/test/repo/pull/123"
        },
        "summary": "Análise do repositório concluída com sucesso! Este é um repositório de demonstração que mostra como implementar webhooks com a API do Cursor."
    }
    
    # Criar assinatura de teste
    import hmac
    import hashlib
    
    payload_json = json.dumps(webhook_payload)
    payload_bytes = payload_json.encode('utf-8')
    
    signature = 'sha256=' + hmac.new(
        b'test_api_key_123',  # Use a mesma chave de API do teste
        payload_bytes,
        hashlib.sha256
    ).hexdigest()
    
    headers = {
        'Content-Type': 'application/json',
        'X-Webhook-Signature': signature,
        'X-Webhook-ID': 'demo_webhook_123',
        'X-Webhook-Event': 'statusChange',
        'User-Agent': 'Cursor-Agent-Webhook/1.0'
    }
    
    try:
        response = requests.post(
            "http://localhost:5000/webhook",
            data=payload_bytes,
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Webhook enviado com sucesso!")
            print("   Status: FINISHED")
            print("   Resumo: Análise concluída")
            
            # Verificar status atualizado
            print("\n4️⃣ Verificando status atualizado...")
            time.sleep(1)
            
            check_agent_status(agent_id)
            
        else:
            print(f"❌ Erro ao enviar webhook: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro ao enviar webhook: {e}")

def check_agent_status(agent_id):
    """Verifica o status atualizado do agente"""
    
    try:
        # Verificar via webhook cache
        response = requests.get(f"http://localhost:5000/api/agents/{agent_id}/status")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status via webhook: {data['status']}")
            print(f"   Última atualização: {time.ctime(data['last_update'])}")
            
            # Verificar conversa
            print("\n5️⃣ Verificando conversa...")
            conv_response = requests.get(f"http://localhost:5000/api/agents/{agent_id}/conversation")
            
            if conv_response.status_code == 200:
                conv_data = conv_response.json()
                print(f"✅ Conversa carregada via: {conv_data.get('source', 'API')}")
                
                if conv_data.get('conversation', {}).get('messages'):
                    print("   Mensagens disponíveis na conversa!")
                else:
                    print("   Conversa processada com sucesso!")
            else:
                print(f"❌ Erro ao carregar conversa: {conv_response.status_code}")
                
        else:
            print(f"❌ Erro ao verificar status: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro ao verificar status: {e}")

def main():
    """Função principal da demonstração"""
    
    print("🔍 CURSOR REPOSITORY ANALYZER - DEMO WEBHOOKS")
    print("=" * 60)
    print("Este script demonstra como o sistema de webhooks")
    print("resolve o problema de dados incompletos na interface.")
    print()
    
    # Verificar se o servidor está rodando
    try:
        response = requests.get("http://localhost:5000", timeout=5)
        if response.status_code == 200:
            print("✅ Servidor Flask detectado!")
            simulate_webhook_reception()
        else:
            print("❌ Servidor não está respondendo corretamente")
    except requests.exceptions.RequestException:
        print("❌ Servidor Flask não está rodando!")
        print("Execute: python app.py")
        return
    
    print("\n" + "=" * 60)
    print("🎉 DEMONSTRAÇÃO CONCLUÍDA!")
    print("=" * 60)
    print("O sistema de webhooks garante que os dados sejam")
    print("recebidos em tempo real, resolvendo o problema")
    print("de acessar /conversation antes da API terminar.")

if __name__ == "__main__":
    main()

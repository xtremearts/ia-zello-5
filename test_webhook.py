#!/usr/bin/env python3
"""
Script para testar o webhook do Cursor
"""

import requests
import json
import hmac
import hashlib
import time

# Configuração
WEBHOOK_URL = "http://localhost:5000/webhook"
# Para teste, use uma chave de API fictícia (em produção use sua chave real)
CURSOR_API_KEY = "test_api_key_123"

def create_test_signature(api_key, payload):
    """Cria assinatura de teste para o webhook usando a chave de API"""
    return 'sha256=' + hmac.new(
        api_key.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

def test_webhook():
    """Testa o webhook com dados simulados"""
    
    # Payload de teste simulando um webhook do Cursor
    test_payload = {
        "event": "statusChange",
        "timestamp": "2024-01-15T10:30:00Z",
        "id": "test_agent_123",
        "status": "FINISHED",
        "source": {
            "repository": "https://github.com/test/repo",
            "ref": "main"
        },
        "target": {
            "url": "https://cursor.com/agents?id=test_agent_123",
            "branchName": "cursor/test-branch",
            "prUrl": "https://github.com/test/repo/pull/123"
        },
        "summary": "Teste de webhook concluído com sucesso"
    }
    
    # Converter para JSON
    payload_json = json.dumps(test_payload)
    payload_bytes = payload_json.encode('utf-8')
    
    # Criar assinatura usando a chave de API
    signature = create_test_signature(CURSOR_API_KEY, payload_bytes)
    
    # Headers do webhook
    headers = {
        'Content-Type': 'application/json',
        'X-Webhook-Signature': signature,
        'X-Webhook-ID': 'test_webhook_123',
        'X-Webhook-Event': 'statusChange',
        'User-Agent': 'Cursor-Agent-Webhook/1.0'
    }
    
    print("Testando webhook...")
    print(f"URL: {WEBHOOK_URL}")
    print(f"Payload: {json.dumps(test_payload, indent=2)}")
    print(f"Signature: {signature}")
    print()
    
    try:
        response = requests.post(
            WEBHOOK_URL,
            data=payload_bytes,
            headers=headers,
            timeout=10
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ Webhook testado com sucesso!")
        else:
            print("❌ Webhook falhou")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro na requisição: {e}")
        print("Certifique-se de que o servidor Flask está rodando em localhost:5000")

def test_agent_status():
    """Testa o endpoint de status do agente"""
    agent_id = "test_agent_123"
    status_url = f"http://localhost:5000/api/agents/{agent_id}/status"
    
    print(f"\nTestando status do agente...")
    print(f"URL: {status_url}")
    
    try:
        response = requests.get(status_url, timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("✅ Status do agente obtido com sucesso!")
        else:
            print("❌ Falha ao obter status do agente")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro na requisição: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("TESTE DO WEBHOOK CURSOR")
    print("=" * 60)
    
    test_webhook()
    test_agent_status()
    
    print("\n" + "=" * 60)
    print("TESTE CONCLUÍDO")
    print("=" * 60)

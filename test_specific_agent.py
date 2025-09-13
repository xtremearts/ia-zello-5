#!/usr/bin/env python3
"""
Script para testar um agente específico que já está FINISHED no Cursor
"""

import requests
import time
import json

def test_specific_agent():
    """Testa o agente específico que está FINISHED no Cursor"""
    
    # ID do agente que você mencionou
    agent_id = "bc-4d08e7c2-ef6d-4fde-a0ee-8a3354434ae4"
    
    print("🔍 TESTE DE AGENTE ESPECÍFICO")
    print("=" * 60)
    print(f"Agent ID: {agent_id}")
    print("Status esperado no Cursor: FINISHED")
    print()
    
    # 1. Testar endpoint de status
    print("1️⃣ Testando endpoint de status...")
    status_url = f"http://localhost:5000/api/agents/{agent_id}/status"
    
    for i in range(3):  # Testar 3 vezes
        try:
            print(f"\n📊 Tentativa {i+1}/3:")
            
            response = requests.get(status_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"   ✅ Status: {data.get('status', 'unknown')}")
                print(f"   📅 Última atualização: {time.ctime(data.get('last_update', 0))}")
                print(f"   🔍 Fonte: {data.get('source', 'unknown')}")
                
                if data.get('status') in ['FINISHED', 'completed']:
                    print("   🎉 Agente concluído!")
                    
                    # 2. Testar endpoint de conversa
                    print("\n2️⃣ Testando endpoint de conversa...")
                    conv_response = requests.get(f"http://localhost:5000/api/agents/{agent_id}/conversation", timeout=10)
                    
                    if conv_response.status_code == 200:
                        conv_data = conv_response.json()
                        print(f"   ✅ Conversa obtida via: {conv_data.get('source', 'unknown')}")
                        
                        if conv_data.get('conversation', {}).get('messages'):
                            messages = conv_data['conversation']['messages']
                            print(f"   💬 Mensagens: {len(messages)}")
                            
                            # Mostrar todas as mensagens do assistente
                            assistant_messages = [msg for msg in messages if msg.get('type') == 'assistant_message']
                            print(f"   🤖 Mensagens do assistente: {len(assistant_messages)}")
                            
                            for i, msg in enumerate(assistant_messages):
                                text = msg.get('text', '')
                                print(f"   📝 Resposta {i+1}: {text[:200]}{'...' if len(text) > 200 else ''}")
                        else:
                            print("   ⚠️ Nenhuma mensagem na conversa")
                    else:
                        print(f"   ❌ Erro na conversa: {conv_response.status_code}")
                        print(f"   📝 Resposta: {conv_response.text}")
                    
                    break
                else:
                    print(f"   ⏳ Status atual: {data.get('status')} (esperado: FINISHED)")
                    
            else:
                print(f"   ❌ Erro HTTP: {response.status_code}")
                print(f"   📝 Resposta: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Erro de conexão: {e}")
        
        if i < 2:  # Não aguardar na última tentativa
            print("   ⏱️ Aguardando 2 segundos...")
            time.sleep(2)
    
    print("\n" + "=" * 60)
    print("🏁 TESTE CONCLUÍDO")

def test_direct_cursor_api():
    """Testa diretamente a API do Cursor para comparar"""
    
    agent_id = "bc-4d08e7c2-ef6d-4fde-a0ee-8a3354434ae4"
    
    print("\n🔍 TESTE DIRETO DA API DO CURSOR")
    print("=" * 60)
    
    # Isso seria feito com sua chave de API real
    print("⚠️  Para testar diretamente a API do Cursor, você precisaria:")
    print("   1. Sua chave de API do Cursor")
    print("   2. Executar: curl -H 'Authorization: Bearer SUA_CHAVE' https://api.cursor.com/v0/agents/{agent_id}")
    print(f"   3. Agent ID: {agent_id}")

if __name__ == "__main__":
    print("⚠️  Certifique-se de que o servidor Flask está rodando em localhost:5000")
    print()
    
    try:
        # Verificar se o servidor está rodando
        response = requests.get("http://localhost:5000", timeout=5)
        if response.status_code == 200:
            print("✅ Servidor Flask detectado!")
            test_specific_agent()
            test_direct_cursor_api()
        else:
            print("❌ Servidor não está respondendo corretamente")
    except requests.exceptions.RequestException:
        print("❌ Servidor Flask não está rodando!")
        print("Execute: python3 app.py")

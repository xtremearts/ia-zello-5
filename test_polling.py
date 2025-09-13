#!/usr/bin/env python3
"""
Script para testar o polling de status de agentes
"""

import requests
import time
import json

def test_agent_polling():
    """Testa o polling de status de um agente específico"""
    
    # ID do agente que você mencionou
    agent_id = "bc-81e63bb3-9b01-4c59-b29c-5de56e58475f"
    
    print("🔍 TESTE DE POLLING DE AGENTE")
    print("=" * 50)
    print(f"Agent ID: {agent_id}")
    print()
    
    # Testar endpoint de status
    status_url = f"http://localhost:5000/api/agents/{agent_id}/status"
    
    print("1️⃣ Testando endpoint de status...")
    
    for i in range(5):  # Testar 5 vezes
        try:
            print(f"\n📊 Tentativa {i+1}/5:")
            
            response = requests.get(status_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                print(f"   ✅ Status: {data.get('status', 'unknown')}")
                print(f"   📅 Última atualização: {time.ctime(data.get('last_update', 0))}")
                print(f"   🔍 Fonte: {data.get('source', 'unknown')}")
                
                if data.get('status') in ['FINISHED', 'completed']:
                    print("   🎉 Agente concluído!")
                    
                    # Testar endpoint de conversa
                    print("\n2️⃣ Testando endpoint de conversa...")
                    conv_response = requests.get(f"http://localhost:5000/api/agents/{agent_id}/conversation", timeout=10)
                    
                    if conv_response.status_code == 200:
                        conv_data = conv_response.json()
                        print(f"   ✅ Conversa obtida via: {conv_data.get('source', 'unknown')}")
                        
                        if conv_data.get('conversation', {}).get('messages'):
                            messages = conv_data['conversation']['messages']
                            print(f"   💬 Mensagens: {len(messages)}")
                            
                            # Mostrar última mensagem do assistente
                            for msg in reversed(messages):
                                if msg.get('type') == 'assistant_message':
                                    print(f"   🤖 Última resposta: {msg.get('text', '')[:100]}...")
                                    break
                        else:
                            print("   ⚠️ Nenhuma mensagem na conversa")
                    else:
                        print(f"   ❌ Erro na conversa: {conv_response.status_code}")
                    
                    break
                elif data.get('status') in ['ERROR', 'FAILED']:
                    print("   ❌ Agente falhou")
                    break
                else:
                    print(f"   ⏳ Aguardando... (status: {data.get('status')})")
                    
            else:
                print(f"   ❌ Erro HTTP: {response.status_code}")
                print(f"   📝 Resposta: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Erro de conexão: {e}")
        
        if i < 4:  # Não aguardar na última tentativa
            print("   ⏱️ Aguardando 3 segundos...")
            time.sleep(3)
    
    print("\n" + "=" * 50)
    print("🏁 TESTE CONCLUÍDO")

if __name__ == "__main__":
    print("⚠️  Certifique-se de que o servidor Flask está rodando em localhost:5000")
    print()
    
    try:
        # Verificar se o servidor está rodando
        response = requests.get("http://localhost:5000", timeout=5)
        if response.status_code == 200:
            print("✅ Servidor Flask detectado!")
            test_agent_polling()
        else:
            print("❌ Servidor não está respondendo corretamente")
    except requests.exceptions.RequestException:
        print("❌ Servidor Flask não está rodando!")
        print("Execute: python3 app.py")

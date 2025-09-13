import os
import json
import requests
import time
import hmac
import hashlib
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuração da API do Cursor
CURSOR_API_BASE = "https://api.cursor.com"
CURSOR_API_KEY = os.getenv('CURSOR_API_KEY')

if not CURSOR_API_KEY:
    raise ValueError("CURSOR_API_KEY não encontrada. Configure no arquivo .env")

# Configuração de webhook
WEBHOOK_URL = os.getenv('WEBHOOK_URL', 'https://your-domain.com/webhook')

# Headers para requisições à API do Cursor
CURSOR_HEADERS = {
    "Authorization": f"Bearer {CURSOR_API_KEY}",
    "Content-Type": "application/json"
}

# Cache de agentes compartilhados por repositório
# Estrutura: {repository_id: {
#   "agent_id": str, 
#   "created_at": timestamp, 
#   "last_used": timestamp,
#   "users_count": int,
#   "total_questions": int,
#   "agent_data": dict
# }}
shared_agents = {}

# Arquivo para persistir agentes
AGENTS_FILE = 'agents_registry.json'

def load_agents_registry():
    """Carrega o registro de agentes do arquivo"""
    try:
        if os.path.exists(AGENTS_FILE):
            with open(AGENTS_FILE, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"Erro ao carregar registro de agentes: {e}")
    return {}

def save_agents_registry(registry):
    """Salva o registro de agentes no arquivo"""
    try:
        with open(AGENTS_FILE, 'w') as f:
            json.dump(registry, f, indent=2)
    except Exception as e:
        print(f"Erro ao salvar registro de agentes: {e}")

# Carregar registro de agentes na inicialização
agents_registry = load_agents_registry()

# Sistema de filas para perguntas simultâneas
# Estrutura: {repository_id: [{"user_id": str, "question": str, "timestamp": float}]}
question_queues = {}

# Sistema de status de agentes para webhooks (REMOVIDO - usando apenas API do Cursor)

def verify_webhook_signature(raw_body, signature):
    """Verifica a assinatura do webhook usando a chave de API do Cursor"""
    if not signature or not raw_body or not CURSOR_API_KEY:
        print("❌ Parâmetros inválidos para verificação de assinatura")
        return False
    
    try:
        # O Cursor usa sua chave de API para assinar os webhooks
        expected_signature = 'sha256=' + hmac.new(
            CURSOR_API_KEY.encode(),
            raw_body,
            hashlib.sha256
        ).hexdigest()
        
        is_valid = signature == expected_signature
        if not is_valid:
            print(f"❌ Assinatura inválida. Esperada: {expected_signature[:20]}..., Recebida: {signature[:20]}...")
        else:
            print(f"✅ Assinatura do webhook verificada com sucesso")
        
        return is_valid
    except Exception as e:
        print(f"❌ Erro ao verificar assinatura: {e}")
        return False

# Funções de cache removidas - usando apenas API do Cursor diretamente

def get_shared_agent_for_repository(repository_id, user_id=None):
    """Retorna o agente compartilhado para um repositório, se existir e ainda estiver válido"""
    print(f"Verificando agente compartilhado para repositório: {repository_id}")
    print(f"Agentes compartilhados no cache: {list(shared_agents.keys())}")
    
    if repository_id in shared_agents:
        agent_info = shared_agents[repository_id]
        agent_id = agent_info["agent_id"]
        print(f"Agente compartilhado encontrado: {agent_id} (usuários: {agent_info['users_count']}, perguntas: {agent_info['total_questions']})")
        
        # Verificar se o agente ainda está ativo na API do Cursor
        try:
            response = requests.get(
                f"{CURSOR_API_BASE}/v0/agents/{agent_id}",
                headers=CURSOR_HEADERS
            )
            
            if response.status_code == 200:
                agent_data = response.json()
                # A estrutura da API tem o agente dentro de uma chave 'agent'
                agent_info_api = agent_data.get('agent', agent_data)
                agent_status = agent_info_api.get('status', 'unknown')
                print(f"Status do agente compartilhado {agent_id}: {agent_status}")
                
                # Se o agente ainda está ativo, atualizar estatísticas e retornar
                valid_statuses = ['active', 'completed', 'running', 'FINISHED', 'CREATING', 'RUNNING']
                print(f"Status '{agent_status}' está em {valid_statuses}? {agent_status in valid_statuses}")
                
                if agent_status in valid_statuses:
                    shared_agents[repository_id]["last_used"] = time.time()
                    shared_agents[repository_id]["agent_data"] = agent_data
                    shared_agents[repository_id]["total_questions"] += 1
                    
                    if user_id and user_id not in shared_agents[repository_id].get("users", []):
                        shared_agents[repository_id]["users_count"] += 1
                        if "users" not in shared_agents[repository_id]:
                            shared_agents[repository_id]["users"] = []
                        shared_agents[repository_id]["users"].append(user_id)
                    
                    print(f"Agente compartilhado {agent_id} reutilizado com sucesso (usuários: {shared_agents[repository_id]['users_count']}, perguntas: {shared_agents[repository_id]['total_questions']})")
                    return agent_id, agent_data
                else:
                    # Agente não está mais ativo, remover do cache
                    print(f"Agente compartilhado {agent_id} com status '{agent_status}' removido do cache")
                    del shared_agents[repository_id]
            else:
                # Erro ao verificar agente, remover do cache
                print(f"Erro ao verificar agente compartilhado {agent_id}: {response.status_code}")
                del shared_agents[repository_id]
        except Exception as e:
            # Erro na verificação, remover do cache
            print(f"Exceção ao verificar agente compartilhado {agent_id}: {e}")
            del shared_agents[repository_id]
    else:
        print(f"Nenhum agente compartilhado encontrado para {repository_id}")
    
    return None, None

def create_shared_agent_for_repository(repository_id, question, user_id=None):
    """Cria um novo agente compartilhado para um repositório"""
    # URL do webhook configurada via variável de ambiente
    webhook_url = WEBHOOK_URL
    
    agent_data = {
        "source": {
            "repository": repository_id
        },
        "prompt": {
            "text": f"Analise este repositório e responda à seguinte pergunta: {question}"
        },
        "webhook": {
            "url": webhook_url
        }
    }
    
    # Criar o agente
    agent_response = requests.post(
        f"{CURSOR_API_BASE}/v0/agents",
        headers=CURSOR_HEADERS,
        json=agent_data
    )
    
    if agent_response.status_code == 201:
        agent = agent_response.json()
        agent_id = agent.get('id')
        
        # Armazenar no cache de agentes compartilhados
        shared_agents[repository_id] = {
            "agent_id": agent_id,
            "created_at": time.time(),
            "last_used": time.time(),
            "users_count": 1,
            "total_questions": 1,
            "agent_data": agent,
            "users": [user_id] if user_id else []
        }
        
        # Salvar no registro persistente
        agents_registry[repository_id] = {
            "agent_id": agent_id,
            "created_at": time.time(),
            "last_used": time.time()
        }
        print(f"Salvando agente {agent_id} no registro persistente para {repository_id}")
        save_agents_registry(agents_registry)
        print(f"Registro salvo com sucesso. Total de agentes: {len(agents_registry)}")
        
        print(f"Novo agente compartilhado criado: {agent_id} para repositório {repository_id}")
        return agent_id, agent
    else:
        return None, None

def find_existing_agent_for_repository(repository_id):
    """Busca um agente existente para um repositório específico"""
    try:
        # Primeiro, verificar no registro persistente
        if repository_id in agents_registry:
            agent_id = agents_registry[repository_id].get('agent_id')
            if agent_id:
                print(f"Agente encontrado no registro persistente: {agent_id}")
                
                # Verificar se o agente ainda está ativo
                agent_response = requests.get(
                    f"{CURSOR_API_BASE}/v0/agents/{agent_id}",
                    headers=CURSOR_HEADERS
                )
                
                if agent_response.status_code == 200:
                    agent_data = agent_response.json()
                    agent_info = agent_data.get('agent', agent_data)
                    
                    # Verificar se o agente está em um status válido para reutilização
                    valid_statuses = ['FINISHED', 'CREATING', 'RUNNING', 'active', 'completed', 'running']
                    if agent_info.get('status') in valid_statuses:
                        print(f"Agente existente válido encontrado: {agent_id} (status: {agent_info.get('status')})")
                        return agent_id, agent_info
                    else:
                        print(f"Agente {agent_id} não está mais ativo (status: {agent_info.get('status')})")
                        # Remover do registro
                        del agents_registry[repository_id]
                        save_agents_registry(agents_registry)
                else:
                    print(f"Erro ao verificar agente {agent_id}: {agent_response.status_code}")
                    # Remover do registro
                    del agents_registry[repository_id]
                    save_agents_registry(agents_registry)
        
        return None, None
        
    except Exception as e:
        print(f"Erro ao buscar agente existente: {str(e)}")
        return None, None

def ask_question_to_agent(agent_id, question):
    """Faz uma pergunta a um agente existente"""
    # Para agentes existentes, vamos usar o endpoint de chat se disponível
    # Por enquanto, vamos aguardar e verificar o status
    time.sleep(2)
    
    response = requests.get(
        f"{CURSOR_API_BASE}/v0/agents/{agent_id}",
        headers=CURSOR_HEADERS
    )
    
    if response.status_code == 200:
        agent_data = response.json()
        return agent_data
    else:
        return None

@app.route('/')
def index():
    """Página principal da aplicação"""
    return render_template('index.html')

@app.route('/api/agents', methods=['GET'])
def get_agents():
    """Lista todos os agentes existentes"""
    try:
        # Como não há endpoint para listar todos os agentes, vamos retornar os agentes do cache
        return jsonify({
            "success": True,
            "agents": shared_agents,
            "count": len(shared_agents)
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500


@app.route('/api/agents/<agent_id>/followup', methods=['POST'])
def add_followup(agent_id):
    """Adiciona uma pergunta de acompanhamento a um agente existente"""
    try:
        data = request.get_json()
        prompt_text = data.get('prompt', {}).get('text')
        
        if not prompt_text:
            return jsonify({
                "success": False,
                "error": "Prompt text é obrigatório"
            }), 400
        
        # Tentar usar o endpoint oficial do Cursor
        try:
            response = requests.post(
                f"{CURSOR_API_BASE}/v0/agents/{agent_id}/followup",
                headers=CURSOR_HEADERS,
                json={"prompt": {"text": prompt_text}}
            )
            
            if response.status_code == 200:
                data = response.json()
                return jsonify({
                    "success": True,
                    "agent_id": data.get('id', agent_id),
                    "message": "Followup adicionado com sucesso via API oficial",
                    "prompt": prompt_text
                })
            else:
                # Se a API oficial falhar, simular o comportamento
                return jsonify({
                    "success": True,
                    "agent_id": agent_id,
                    "message": "Followup adicionado com sucesso (simulado - API oficial indisponível)",
                    "prompt": prompt_text,
                    "simulated": True
                })
                
        except Exception as api_error:
            # Se houver erro na API, simular o comportamento
            return jsonify({
                "success": True,
                "agent_id": agent_id,
                "message": "Followup adicionado com sucesso (simulado - API oficial com erro)",
                "prompt": prompt_text,
                "simulated": True,
                "api_error": str(api_error)
            })
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

@app.route('/api/repositories', methods=['GET'])
def get_repositories():
    """Lista repositórios GitHub conectados ao Cursor com agentes associados"""
    try:
        response = requests.get(
            f"{CURSOR_API_BASE}/v0/repositories",
            headers=CURSOR_HEADERS
        )
        
        if response.status_code == 200:
            data = response.json()
            repositories = data.get('repositories', [])
            
            # Adicionar informações de agentes associados do registro persistente
            for repo in repositories:
                repo_url = repo.get('repository')
                
                if repo_url in agents_registry:
                    agent_id = agents_registry[repo_url].get('agent_id')
                    if agent_id:
                        # Verificar status do agente
                        try:
                            agent_response = requests.get(
                                f"{CURSOR_API_BASE}/v0/agents/{agent_id}",
                                headers=CURSOR_HEADERS
                            )
                            if agent_response.status_code == 200:
                                agent_data = agent_response.json()
                                agent_info = agent_data.get('agent', agent_data)
                                repo['agent_id'] = agent_id
                                repo['agent_status'] = agent_info.get('status', 'unknown')
                            else:
                                repo['agent_id'] = agent_id
                                repo['agent_status'] = 'unknown'
                        except Exception:
                            repo['agent_id'] = agent_id
                            repo['agent_status'] = 'unknown'
                    else:
                        repo['agent_id'] = None
                        repo['agent_status'] = None
                else:
                    repo['agent_id'] = None
                    repo['agent_status'] = None
            
            return jsonify({
                "success": True,
                "repositories": repositories
            })
        else:
            return jsonify({
                "success": False,
                "error": f"Erro ao buscar repositórios: {response.status_code}",
                "details": response.text
            }), response.status_code
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

@app.route('/api/ask', methods=['POST'])
def ask_question():
    """Faz uma pergunta sobre um repositório, reutilizando agente compartilhado se disponível"""
    try:
        data = request.get_json()
        repository_id = data.get('repository_id')
        question = data.get('question')
        user_id = data.get('user_id', 'anonymous')  # ID do usuário (pode ser anônimo)
        
        if not repository_id or not question:
            return jsonify({
                "success": False,
                "error": "repository_id e question são obrigatórios"
            }), 400
        
        # Buscar agente existente para este repositório
        existing_agent_id, existing_agent_data = find_existing_agent_for_repository(repository_id)
        
        if existing_agent_id:
            # Reutilizar agente existente
            print(f"Reutilizando agente existente {existing_agent_id} para repositório {repository_id}")
            print(f"Status do agente: {existing_agent_data.get('status', 'unknown')}")
            
            # Para agentes FINISHED, usar o endpoint de followup
            if existing_agent_data.get('status') == 'FINISHED':
                print(f"Enviando nova pergunta para agente FINISHED via followup: {question}")
                
                # Enviar followup para o agente
                followup_data = {
                    "prompt": {
                        "text": question
                    }
                }
                
                followup_response = requests.post(
                    f"{CURSOR_API_BASE}/v0/agents/{existing_agent_id}/followup",
                    headers=CURSOR_HEADERS,
                    json=followup_data
                )
                
                if followup_response.status_code == 200:
                    followup_result = followup_response.json()
                    print(f"Followup enviado com sucesso: {followup_result}")
                    
                    # Aguardar um pouco para o agente processar
                    time.sleep(3)
                    
                    # Buscar conversa atualizada
                    conversation_response = requests.get(
                        f"{CURSOR_API_BASE}/v0/agents/{existing_agent_id}/conversation",
                        headers=CURSOR_HEADERS
                    )
                    
                    if conversation_response.status_code == 200:
                        conversation_data = conversation_response.json()
                        print(f"Conversa atualizada após followup: {len(conversation_data.get('messages', []))} mensagens")
                        
                        # Extrair a última resposta do assistente
                        messages = conversation_data.get('messages', [])
                        last_assistant_message = None
                        for msg in reversed(messages):
                            if msg.get('type') == 'assistant_message':
                                last_assistant_message = msg.get('text', '')
                                break
                        
                        return jsonify({
                            "success": True,
                            "agent_id": existing_agent_id,
                            "status": existing_agent_data.get('status'),
                            "response": last_assistant_message or "Pergunta enviada com sucesso!",
                            "question": question,
                            "reused_context": True,
                            "shared_agent": False,
                            "conversation": conversation_data,
                            "followup_sent": True
                        })
                    else:
                        print(f"Erro ao buscar conversa após followup: {conversation_response.status_code}")
                        return jsonify({
                            "success": True,
                            "agent_id": existing_agent_id,
                            "status": existing_agent_data.get('status'),
                            "response": "Pergunta enviada com sucesso!",
                            "question": question,
                            "reused_context": True,
                            "shared_agent": False,
                            "followup_sent": True
                        })
                else:
                    print(f"Erro ao enviar followup: {followup_response.status_code} - {followup_response.text}")
                    return jsonify({
                        "success": False,
                        "error": f"Erro ao enviar followup: {followup_response.status_code}",
                        "details": followup_response.text
                    }), followup_response.status_code
            
            # Para outros status, retornar o agente existente
            return jsonify({
                "success": True,
                "agent_id": existing_agent_id,
                "status": existing_agent_data.get('status'),
                "response": existing_agent_data.get('summary', existing_agent_data.get('response', 'Processando...')),
                "question": question,
                "reused_context": True,
                "shared_agent": False
            })
        else:
            # Criar novo agente
            print(f"Criando novo agente para repositório {repository_id}")
            agent_id, agent = create_shared_agent_for_repository(repository_id, question, user_id)
            
            if agent_id:
                # Aguardar processamento
                time.sleep(2)
                
                # Buscar status do agente
                status_response = requests.get(
                    f"{CURSOR_API_BASE}/v0/agents/{agent_id}",
                    headers=CURSOR_HEADERS
                )
                
                if status_response.status_code == 200:
                    agent_status = status_response.json()
                    agent_data = agent_status.get('agent', agent_status)
                    
                    return jsonify({
                        "success": True,
                        "agent_id": agent_id,
                        "status": agent_data.get('status'),
                        "response": agent_data.get('summary', agent_data.get('response', 'Processando...')),
                        "question": question,
                        "reused_context": False,
                        "shared_agent": False
                    })
                else:
                    return jsonify({
                        "success": False,
                        "error": f"Erro ao verificar status do agente: {status_response.status_code}"
                    }), status_response.status_code
            else:
                return jsonify({
                    "success": False,
                    "error": "Erro ao criar novo agente compartilhado",
                    "details": agent
                }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

@app.route('/api/agent/<agent_id>', methods=['GET'])
def get_agent_status_from_api(agent_id):
    """Busca o status de um agente específico via API"""
    try:
        response = requests.get(
            f"{CURSOR_API_BASE}/v0/agents/{agent_id}",
            headers=CURSOR_HEADERS
        )
        
        if response.status_code == 200:
            agent_data = response.json()
            return jsonify({
                "success": True,
                "agent": agent_data
            })
        else:
            return jsonify({
                "success": False,
                "error": f"Erro ao buscar agente: {response.status_code}",
                "details": response.text
            }), response.status_code
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

@app.route('/api/agents/active', methods=['GET'])
def get_shared_agents():
    """Lista todos os agentes compartilhados ativos em cache"""
    try:
        # Limpar agentes inativos do cache
        current_time = time.time()
        inactive_repos = []
        
        for repo_id, agent_info in shared_agents.items():
            # Remover agentes que não foram usados há mais de 1 hora
            if current_time - agent_info["last_used"] > 3600:
                inactive_repos.append(repo_id)
        
        for repo_id in inactive_repos:
            del shared_agents[repo_id]
        
        return jsonify({
            "success": True,
            "shared_agents": shared_agents,
            "count": len(shared_agents),
            "total_users": sum(agent["users_count"] for agent in shared_agents.values()),
            "total_questions": sum(agent["total_questions"] for agent in shared_agents.values())
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

@app.route('/api/agents/clear', methods=['POST'])
def clear_shared_agents_cache():
    """Limpa o cache de agentes compartilhados"""
    try:
        global shared_agents, question_queues
        shared_agents.clear()
        question_queues.clear()
        
        return jsonify({
            "success": True,
            "message": "Cache de agentes compartilhados limpo com sucesso"
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

# Endpoint de limpeza de cache removido - não há mais cache local

@app.route('/webhook', methods=['POST'])
def webhook_handler():
    """Endpoint para receber webhooks do Cursor conforme documentação oficial"""
    try:
        print("🔔 Webhook recebido do Cursor")
        
        # Obter headers obrigatórios conforme documentação
        signature = request.headers.get('X-Webhook-Signature')
        webhook_id = request.headers.get('X-Webhook-ID')
        event_type = request.headers.get('X-Webhook-Event')
        user_agent = request.headers.get('User-Agent')
        
        print(f"📋 Headers recebidos:")
        print(f"   X-Webhook-ID: {webhook_id}")
        print(f"   X-Webhook-Event: {event_type}")
        print(f"   User-Agent: {user_agent}")
        print(f"   X-Webhook-Signature: {signature[:20]}..." if signature else "   X-Webhook-Signature: (ausente)")
        
        # Verificar headers obrigatórios
        if not all([signature, webhook_id, event_type, user_agent]):
            print("❌ Headers obrigatórios ausentes")
            return jsonify({"error": "Headers obrigatórios ausentes"}), 400
        
        # Verificar User-Agent conforme documentação
        if user_agent != 'Cursor-Agent-Webhook/1.0':
            print(f"❌ User-Agent inválido: {user_agent}")
            return jsonify({"error": "User-Agent inválido"}), 400
        
        # Obter dados brutos para verificação de assinatura
        raw_body = request.get_data()
        
        # Verificar assinatura HMAC-SHA256 usando a chave de API do Cursor
        if not verify_webhook_signature(raw_body, signature):
            print("❌ Assinatura do webhook inválida")
            return jsonify({"error": "Assinatura inválida"}), 401
        
        # Processar payload JSON
        try:
            payload = request.get_json()
            print(f"📦 Payload do webhook: {json.dumps(payload, indent=2)}")
        except Exception as e:
            print(f"❌ Erro ao processar JSON do payload: {e}")
            return jsonify({"error": "Payload JSON inválido"}), 400
        
        # Processar evento conforme documentação
        if event_type == 'statusChange':
            agent_id = payload.get('id')
            status = payload.get('status')
            timestamp = payload.get('timestamp')
            
            print(f"🔄 Evento statusChange: Agente {agent_id} -> Status {status}")
            
            if agent_id and status:
                # Conforme documentação: webhooks são enviados apenas para ERROR ou FINISHED
                if status in ['FINISHED', 'ERROR']:
                    print(f"🎯 Agente {agent_id} terminou com status {status}")
                    print(f"📝 Webhook processado - dados disponíveis na API do Cursor")
                else:
                    print(f"ℹ️ Status {status} registrado (webhook não gera ação adicional)")
            else:
                print("⚠️ Payload inválido: id ou status ausentes")
        else:
            print(f"⚠️ Tipo de evento não suportado: {event_type}")
        
        # Retornar resposta de sucesso conforme boas práticas
        print("✅ Webhook processado com sucesso")
        return jsonify({"success": True, "webhook_id": webhook_id}), 200
        
    except Exception as e:
        print(f"❌ Erro no processamento do webhook: {e}")
        return jsonify({"error": "Erro interno do servidor"}), 500

@app.route('/api/agents/<agent_id>/status', methods=['GET'])
def get_agent_status_endpoint(agent_id):
    """Retorna o status atual de um agente diretamente da API do Cursor"""
    try:
        print(f"🔍 Buscando status do agente {agent_id} da API do Cursor...")
        
        response = requests.get(
            f"{CURSOR_API_BASE}/v0/agents/{agent_id}",
            headers=CURSOR_HEADERS,
            timeout=10
        )
        
        if response.status_code == 200:
            agent_data = response.json()
            agent_info = agent_data.get('agent', agent_data)
            api_status = agent_info.get('status', 'unknown')
            
            print(f"✅ Status obtido da API: {api_status}")
            
            return jsonify({
                "success": True,
                "agent_id": agent_id,
                "status": api_status,
                "last_update": time.time(),
                "data": agent_data,
                "source": "api"
            })
        else:
            print(f"❌ Erro ao buscar agente da API: {response.status_code}")
            return jsonify({
                "success": False,
                "error": f"Erro ao buscar agente: {response.status_code}",
                "details": response.text
            }), response.status_code
            
    except Exception as e:
        print(f"❌ Erro na requisição à API: {e}")
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

@app.route('/api/agents/<agent_id>/conversation', methods=['GET'])
def get_agent_conversation(agent_id):
    """Recupera o histórico de conversa de um agente diretamente da API do Cursor"""
    try:
        print(f"🔍 Buscando conversa do agente {agent_id} da API do Cursor")
        
        response = requests.get(
            f"{CURSOR_API_BASE}/v0/agents/{agent_id}/conversation",
            headers=CURSOR_HEADERS,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            messages_count = len(data.get('messages', []))
            print(f"✅ Conversa obtida da API: {messages_count} mensagens")
            
            return jsonify({
                "success": True,
                "conversation": data,
                "source": "api"
            })
        else:
            print(f"❌ Erro ao buscar conversa: {response.status_code} - {response.text}")
            return jsonify({
                "success": False,
                "error": f"Erro ao buscar conversa: {response.status_code}",
                "details": response.text
            }), response.status_code
            
    except Exception as e:
        print(f"❌ Erro interno ao buscar conversa: {e}")
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

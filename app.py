import os
import requests
import json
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

# Headers para requisições à API do Cursor
CURSOR_HEADERS = {
    "Authorization": f"Bearer {CURSOR_API_KEY}",
    "Content-Type": "application/json"
}

@app.route('/')
def index():
    """Página principal da aplicação"""
    return render_template('index.html')

@app.route('/api/repositories', methods=['GET'])
def get_repositories():
    """Lista repositórios GitHub conectados ao Cursor"""
    try:
        response = requests.get(
            f"{CURSOR_API_BASE}/v0/repositories",
            headers=CURSOR_HEADERS
        )
        
        if response.status_code == 200:
            data = response.json()
            repositories = data.get('repositories', [])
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
    """Cria um agente e faz uma pergunta sobre um repositório"""
    try:
        data = request.get_json()
        repository_id = data.get('repository_id')
        question = data.get('question')
        
        if not repository_id or not question:
            return jsonify({
                "success": False,
                "error": "repository_id e question são obrigatórios"
            }), 400
        
        # Criar um agente para o repositório
        agent_data = {
            "source": {
                "repository": repository_id
            },
            "prompt": {
                "text": f"Analise este repositório e responda à seguinte pergunta: {question}"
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
            
            # Aguardar um pouco para o agente processar
            import time
            time.sleep(2)
            
            # Buscar o status do agente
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
                    "question": question
                })
            else:
                return jsonify({
                    "success": False,
                    "error": f"Erro ao verificar status do agente: {status_response.status_code}"
                }), status_response.status_code
        else:
            return jsonify({
                "success": False,
                "error": f"Erro ao criar agente: {agent_response.status_code}",
                "details": agent_response.text
            }), agent_response.status_code
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }), 500

@app.route('/api/agent/<agent_id>', methods=['GET'])
def get_agent_status(agent_id):
    """Busca o status de um agente específico"""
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

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

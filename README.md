# 🔍 Cursor Repository Analyzer

Uma interface web avançada que permite fazer perguntas sobre seus repositórios GitHub usando a API de Background Agents do Cursor com **webhooks em tempo real**.

## ✨ Funcionalidades

- 📁 **Listar repositórios** GitHub conectados ao Cursor
- ❓ **Fazer perguntas** sobre qualquer repositório
- 🤖 **Usar Background Agents** do Cursor para análise inteligente
- ⚡ **Webhooks em tempo real** para atualizações instantâneas
- 💬 **Interface amigável** com respostas em tempo real
- 📱 **Design responsivo** para desktop e mobile
- 🔄 **Sistema de cache** para reutilização de agentes
- 🛡️ **Verificação de assinatura** para segurança dos webhooks

## 🚀 Como Usar

### 1. Configuração Inicial

1. **Obtenha sua chave da API do Cursor:**
   - Acesse [Cursor Dashboard](https://cursor.com/dashboard)
   - Vá para Integrations
   - Crie uma nova chave de API

2. **Configure as variáveis de ambiente:**
   ```bash
   cp env.example .env
   ```
   Edite o arquivo `.env` e configure:
   ```
   CURSOR_API_KEY=sua_chave_aqui
   WEBHOOK_SECRET=seu_secret_webhook_aqui
   WEBHOOK_BASE_URL=https://seu-dominio.com
   ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

### 2. Executar a Aplicação

```bash
python app.py
```

A aplicação estará disponível em: `http://localhost:5000`

### 3. Configurar Webhooks (Opcional)

A [documentação oficial do Cursor](https://docs.cursor.com/en/background-agent/api/webhooks) confirma que é possível criar agentes com webhook URL, mas não especifica onde configurar no Cursor.

**Para usar webhooks:**

1. **Configure as variáveis de ambiente:**
   ```bash
   WEBHOOK_URL=https://seu-dominio.com/webhook
   WEBHOOK_SECRET=seu_secret_aqui
   ```

2. **Configure no Cursor** (você precisa descobrir onde):
   - URL do webhook: `https://seu-dominio.com/webhook`
   - Secret: mesmo valor de `WEBHOOK_SECRET`

3. **Para desenvolvimento local, use ngrok:**
   ```bash
   ngrok http 5000
   # Use a URL fornecida pelo ngrok
   ```

4. **Teste o webhook:**
   ```bash
   python test_webhook.py
   ```

**Sem webhook configurado:**
- Sistema usa polling tradicional
- Funciona normalmente, mas sem atualizações em tempo real

### 4. Usar a Interface

1. **Carregue seus repositórios** clicando em "Carregar Repositórios"
2. **Selecione um repositório** clicando nele
3. **Digite sua pergunta** no campo de texto
4. **Clique em "Fazer Pergunta"** e aguarde a resposta

## 📋 Exemplos de Perguntas

- "O que este repositório faz?"
- "Como funciona a autenticação neste projeto?"
- "Quais são as principais funcionalidades implementadas?"
- "Explique a arquitetura do sistema"
- "Quais dependências externas são usadas?"
- "Como está estruturado o banco de dados?"
- "Quais são os endpoints da API?"

## 🏗️ Arquitetura

### Backend (Flask)
- **`app.py`**: Servidor Flask principal
- **Endpoints**:
  - `GET /api/repositories`: Lista repositórios GitHub
  - `POST /api/ask`: Cria agente e faz pergunta
  - `GET /api/agent/<id>`: Verifica status do agente

### Frontend (HTML/CSS/JavaScript)
- **Interface responsiva** com design moderno
- **Comunicação AJAX** com o backend
- **Estados de loading** e tratamento de erros
- **Atualização automática** do status dos agentes
- **Polling inteligente** com prioridade para webhooks

## ⚡ Melhorias com Webhooks

### Problema Resolvido
Antes, quando você acessava a rota `/conversation`, a API do Cursor ainda não havia terminado a resposta, resultando em dados incompletos ou vazios.

### Solução Implementada
1. **Webhooks em Tempo Real**: O Cursor envia notificações instantâneas quando o agente muda de status
2. **Cache Inteligente**: Status e conversas são armazenados localmente para acesso imediato
3. **Verificação de Segurança**: Assinatura HMAC-SHA256 garante que os webhooks são autênticos
4. **Fallback Robusto**: Se webhooks falharem, o sistema volta para polling tradicional
5. **Interface Responsiva**: Atualizações em tempo real na interface do usuário

### Como Funciona
1. Usuário faz uma pergunta
2. Agente é criado com URL do webhook
3. Cursor processa a pergunta em background
4. Quando termina, Cursor envia webhook para `/webhook`
5. Sistema atualiza cache e notifica interface
6. Usuário vê resposta instantaneamente

### Novos Endpoints
- `POST /webhook` - **Webhook do Cursor para atualizações em tempo real**
- `GET /api/agents/<id>/status` - **Status do agente via webhook cache**
- `GET /api/agents/<id>/conversation` - **Conversa do agente com prioridade para webhook**

## 🔧 Configuração da API do Cursor

A aplicação usa a [API de Background Agents do Cursor](https://docs.cursor.com/en/background-agent/api/overview):

- **Base URL**: `https://api.cursor.com`
- **Autenticação**: Bearer Token
- **Endpoints utilizados**:
  - `GET /v0/repositories`: Listar repositórios
  - `POST /v0/agents`: Criar agentes
  - `GET /v0/agents/{id}`: Status do agente

## 💰 Custos

⚠️ **Importante**: A API do Cursor tem custos baseados no uso:
- **Pro**: Inclui US$ 20 de uso de agentes via API
- **Pro Plus**: Inclui US$ 70 de uso
- **Ultra**: Inclui US$ 400 de uso

Uso adicional é cobrado separadamente.

## 🛠️ Desenvolvimento

### Estrutura do Projeto
```
ia-zello-5/
├── app.py                 # Servidor Flask principal
├── webhook_config.py      # Configuração de webhooks
├── test_webhook.py        # Script de teste de webhooks
├── requirements.txt       # Dependências Python
├── env.example           # Exemplo de configuração
├── agents_registry.json  # Cache de agentes (gerado automaticamente)
├── templates/
│   └── index.html        # Interface web com webhooks
└── README.md             # Documentação
```

### Dependências
- **Flask**: Framework web
- **requests**: Cliente HTTP para API do Cursor
- **python-dotenv**: Gerenciamento de variáveis de ambiente
- **flask-cors**: CORS para requisições cross-origin

## 🐛 Solução de Problemas

### Erro de Autenticação
- Verifique se a chave da API está correta no arquivo `.env`
- Confirme se a chave tem permissões adequadas

### Nenhum Repositório Encontrado
- Verifique se sua conta GitHub está conectada ao Cursor
- Confirme se os repositórios têm as permissões necessárias

### Erro ao Criar Agente
- Verifique se o repositório existe e está acessível
- Confirme se você tem permissões de leitura no repositório

## 📞 Suporte

Para dúvidas sobre a API do Cursor:
- [Documentação Oficial](https://docs.cursor.com/en/background-agent/api/overview)
- [Discord #background-agent](https://discord.gg/cursor)
- Email: background-agent-feedback@cursor.com

## 📄 Licença

Este projeto é para fins educacionais e de demonstração.

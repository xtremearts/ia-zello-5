# Z-Wiki Repository Analyzer

Uma aplicação web moderna para fazer perguntas inteligentes sobre repositórios GitHub usando a API do Cursor. Interface estilo ChatGPT com design limpo e funcional.

## 🚀 Funcionalidades

- **Análise de Repositórios**: Faça perguntas sobre qualquer repositório GitHub conectado ao Cursor
- **Interface Moderna**: Design limpo estilo ChatGPT com tema escuro e acentos laranja
- **Formatação Markdown**: Respostas formatadas com headers, listas, código e texto em negrito
- **Polling Inteligente**: Acompanha o progresso da análise em tempo real
- **Reutilização de Agentes**: Reutiliza agentes existentes para perguntas relacionadas
- **Responsivo**: Funciona perfeitamente em desktop e mobile

## 📋 Pré-requisitos

- Python 3.8+
- Chave da API do Cursor
- Repositórios GitHub conectados ao Cursor

## 🛠️ Instalação

1. **Clone o repositório**
   ```bash
   git clone <url-do-repositorio>
   cd ia-zello-5
   ```

2. **Crie um ambiente virtual**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # Linux/Mac
   # ou
   venv\Scripts\activate     # Windows
   ```

3. **Instale as dependências**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure as variáveis de ambiente**
   ```bash
   cp env.example .env
   ```
   
   Edite o arquivo `.env` e adicione sua chave da API do Cursor:
   ```
   CURSOR_API_KEY=sua_chave_api_cursor_aqui
   ```

5. **Execute a aplicação**
   ```bash
   python app.py
   ```

6. **Acesse no navegador**
   ```
   http://localhost:5000
   ```

## 🔑 Como obter a chave da API do Cursor

1. Acesse [https://cursor.com/settings/api](https://cursor.com/settings/api)
2. Faça login com sua conta
3. Gere uma nova chave de API
4. Copie a chave e cole no arquivo `.env`

## 📖 Como usar

1. **Carregue seus repositórios**
   - Clique em "🔄 Carregar Repositórios"
   - Selecione um repositório da lista

2. **Faça uma pergunta**
   - Digite sua pergunta no campo de texto
   - Pressione Enter ou clique em "Enviar"
   - Aguarde a análise ser concluída

3. **Exemplos de perguntas**
   - "O que este repositório faz?"
   - "Como funciona a autenticação?"
   - "Quais são as principais funcionalidades?"
   - "Explique a arquitetura do projeto"

## 🎨 Interface

- **Tema escuro** com tons de preto e cinza
- **Acentos laranja** para elementos importantes
- **Grid compacto** para lista de repositórios
- **Chat fluido** com formatação markdown
- **Responsivo** para todos os dispositivos

## 🔧 Estrutura do Projeto

```
ia-zello-5/
├── app.py                 # Aplicação Flask principal
├── templates/
│   └── index.html        # Interface web
├── requirements.txt      # Dependências Python
├── env.example          # Exemplo de configuração
├── agents_registry.json # Registro de agentes
└── README.md           # Este arquivo
```

## 🚀 Endpoints da API

- `GET /` - Página principal
- `GET /api/repositorios` - Lista repositórios
- `POST /api/perguntar` - Faz uma pergunta
- `GET /api/agentes/<id>/status` - Status do agente
- `GET /api/agentes/<id>/conversa` - Conversa do agente

## 🐛 Solução de Problemas

**Erro: "CURSOR_API_KEY não encontrada"**
- Verifique se o arquivo `.env` existe
- Confirme se a chave está correta no arquivo

**Erro: "Nenhum repositório encontrado"**
- Verifique se você tem repositórios conectados ao Cursor
- Confirme se a chave da API está válida

**Interface não carrega**
- Verifique se o servidor está rodando na porta 5000
- Confirme se não há erros no console do navegador

## 📝 Licença

Este projeto é de uso livre para fins educacionais e pessoais.

## 🤝 Contribuição

Contribuições são bem-vindas! Sinta-se à vontade para:
- Reportar bugs
- Sugerir melhorias
- Enviar pull requests

---

**Desenvolvido com ❤️ para facilitar a análise de repositórios GitHub**
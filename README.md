# 📅 UnB Schedule CLI (Agente Grade)

**Automação Terminal-Native & Agente LLM para Montagem de Grade Horária na UnB.**

O **UnB Schedule CLI** é uma ferramenta de linha de comando desenvolvida em Python para transformar o processo manual e repetitivo de montagem de grade horária acadêmica em um fluxo automatizado. Ele consome dados reais da oferta de turmas da UnB e usa Inteligência Artificial para gerar opções de horários ideais sem conflitos, respeitando as preferências do usuário.

---

## 🛠️ Como funciona (Arquitetura)

O projeto é estruturado em módulos independentes com responsabilidades bem separadas:

```mermaid
graph TD
    User([Usuário]) -->|unb-grade fetch| CLI[cli.py]
    CLI -->|Request HTTP| Fetcher[fetcher.py]
    Fetcher -->|Busca dados| API[API Sua Grade UnB]
    API -->|Retorna JSON| Fetcher
    Fetcher -->|Salva| Cache[grade_raw.json]
    
    User -->|unb-grade solve| CLI
    Cache -->|Lê dados| CLI
    CLI -->|Envia dados + Prompt| Agent[agent.py]
    Agent -->|Prompt de Otimização| Gemini[Gemini API]
    Gemini -->|Retorna Escolhas JSON| Agent
    Agent -->|Valida escolhas reais| CLI
    CLI -->|Renderiza Tabela Rich| User
```

- **`fetcher.py`**: Consome a API pública do projeto *Sua Grade UnB* para coletar matérias e turmas do período corrente.
- **`agent.py`**: Comunica-se com o Gemini 2.5 Flash Lite para selecionar combinações viáveis baseadas nas restrições fornecidas.
- **`cli.py`**: Interface de console que desenha as tabelas de horários de forma rica e limpa no terminal utilizando a biblioteca `Rich`.

---

## 🚀 Como Configurar e Rodar o Projeto

### Pré-requisitos
- Python 3.10 ou superior
- Uma chave de API do Gemini (obtida gratuitamente em [AI Studio](https://aistudio.google.com))

### 1. Clonar o repositório e entrar na pasta
```bash
git clone <URL_DO_SEU_REPOSITORIO>
cd AgenteGrade
```

### 2. Criar e ativar o ambiente virtual (venv)
No macOS/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```
No Windows (Prompt de Comando):
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

### 3. Instalar as dependências
```bash
pip install -r requirements.txt
```

### 4. Configurar as variáveis de ambiente
Crie um arquivo `.env` na raiz do projeto (copiando o modelo `.env` caso exista) e adicione sua chave de API do Gemini:
```env
GEMINI_API_KEY=sua_chave_aqui
```

---

## 💻 Como Usar

O fluxo de uso consiste em duas etapas simples:

### Passo 1: Buscar as turmas disponíveis (Fetch)
Busque os dados das matérias que você quer cursar inserindo os códigos separados por vírgula. Os dados serão salvos localmente.
```bash
python -m unb_grade.cli fetch --codes FGA0142,FGA0313,FGA0124,FGA0315
```

### Passo 2: Otimizar e Sugerir a Grade (Solve)
Passe suas restrições em linguagem natural (ex: preferência de turno, dias específicos de folga). O agente vai propor as melhores combinações:
```bash
python -m unb_grade.cli solve --prompt "quero apenas aulas no período matutino"
```

---

## 🤝 Como Contribuir

Contribuições de alunos da UnB (e de qualquer outra pessoa) são super bem-vindas! Para contribuir:

1. Faça um **Fork** deste repositório.
2. Crie uma branch para sua modificação: `git checkout -b feature/minha-melhoria`.
3. Faça o commit das suas alterações seguindo o padrão de commits convencionais (ex: `feat: adicao de novos filtros de turno`).
4. Envie as alterações para o seu fork: `git push origin feature/minha-melhoria`.
5. Abra um **Pull Request** detalhando o que foi feito.

---

## 📝 Licença

Este projeto é open source e licenciado sob a [Licença MIT](LICENSE).

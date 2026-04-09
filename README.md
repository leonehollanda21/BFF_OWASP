# Projeto TCC - Synapse Energy

Bem-vindo ao repositório estrutural do projeto **Synapse Energy**, desenvolvido como Trabalho de Conclusão de Curso (TCC). 

## 🎯 Objetivo e Finalidade do Projeto

O Synapse Energy é uma solução arquitetural focada em duas grandes vertentes:
1. **Regras de Negócio**: Um sistema de Gestão para Consumidores do Grupo A voltado para o Mercado Livre de Energia, facilitando o gerenciamento de Contratos (ACL e CUSD), medição, simulações e monitoramento.
2. **Ecossistema de Segurança Inovador (Foco de Pesquisa)**: A aplicação emprega uma arquitetura de segurança híbrida, servindo como laboratório e validação de bloqueio usando Inteligência Artificial e heurística no bloqueio de ciberataques avançados. O ecossistema protege o trafego REST baseando-se no framework **OWASP Top 10** ao analisar payloads (corpos JSON) suspeitos interceptados nas requisições.

## 🏗️ Estrutura do Repositório (Arquitetura)

O sistema foi arquitetado com separação de responsabilidades (Backend Core + API Gateway de Segurança). Dentro da pasta `/TCC`, você encontrará dois serviços essenciais:

### 1. `BFF_SynEng` (Backend For Frontend - Segurança Híbrida)
O ponto de entrada de todas as integrações com os clientes e front-end.
- **Tecnologias:** Java 17, Spring Boot 3.x.
- **Responsabilidade:** Atuar como *Proxy/API Gateway* com uma barreira defensiva inteligente.
- **Funcionamento:** As requisições HTTP para a aplicação não atingem o banco de dados diretamente. Elas batem no BFF, onde um filtro analisa estaticamente a estrutura. Caso passe na análise primária, a requisição é empacotada e enviada via API para uma IA Generativa Local (Ollama - Llama 3.2), que identifica e reprova intenções maliciosas (SQL Injection, Logic Flaws). Para garantir alta performance e economizar inferência da IA, as validações ficam em um sistema de *Cache distribuído* de curto prazo. As requisições seguras são repassadas internamente ao Backend FastAPI.

### 2. `synapse_energy` (Core Backend)
A camada que efetivamente possui regras de negócio sobre o mercado de energia no Brasil.
- **Tecnologias:** Python, FastAPI, SQLAlchemy (PostgreSQL / Relacional).
- **Responsabilidades:** 
  - Gerenciamento de empresas fornecedoras, clientes e unidades consumidoras.
  - Orquestração do faturamento e validação de Medição de Energia.
  - Rotas e tabelas relacionadas à auditoria, alertas e simulação de negócio.
- **Acesso Restrito:** Este serviço é feito para ficar isolado em camada de rede privada, onde seu único meio de entrada seguro vem do BFF de Segurança.

## 🚀 Como Executar o Ecossistema Localmente

Para iniciar toda a Stack do projeto na sua máquina de desenvolvimento de forma integrada, siga o mapeamento dos 3 pilares abaixo:

1. **Inteligência Artificial (Ollama Engine)**
   - É necessário ter o serviço de inferência Ollama instalado.
   - Execute o modelo suportado e mantenha o processo de escuta (tipicamente rodando em `localhost:11434`):
     ```bash
     ollama run llama3.2:latest 
     ```
2. **Subir Serviço Core de Negócio (synapse_energy)**
   - Navegue até `cd synapse_energy`.
   - (Recomendado) Use / ative seu Virtual Environment (venv) contendo os pacotes que estão declarados em seu `requirements.txt`.
   - Inicialize o backend FastAPI usando o script do Uvicorn ou docker-compose fornecido na pasta. Por padrão os microsserviços do FastAPI escutam em `http://localhost:8000`.
3. **Subir Barreira/Gateway de Autenticação (BFF_SynEng)**
   - Navegue até `cd BFF_SynEng`.
   - Inicie o projeto Spring Boot:
     ```bash
     ./mvnw spring-boot:run
     ```
   - O BFF irá operar em `http://localhost:8080`. Note que o ideal é acessar o Swagger e as chamadas via esta porta 8080 para assegurar que as validações e cache da inteligência artificial estão vigentes antes de bater no Python.

---

> 💡 **Nota de Aprofundamento Legal/Segurança:** Para detalhes profundos sobre como os testes de intrusão do OWASP (A01, A03, etc.) acontecem, diagramas de requisição ou informações de deploy específicos da esteira, explore o arquivo `README.md` localizado dentro de cada uma das subpastas respectivas listadas acima.

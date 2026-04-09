# Desafios de Desenvolvimento e Limitações Arquiteturais do BFF

Este documento detalha os principais desafios técnicos enfrentados na implementação deste BFF focado em Segurança (Security-First) e, principalmente, esclarece **por que algumas categorias do OWASP Top 10 não podem ser mitigadas ou testadas exclusivamente dentro do escopo de um BFF**.

---

## 1. Desafios Enfrentados na Implementação

### 1.1. Orquestração entre Ferramentas Distintas
Criar um ecossistema que liga o **Spring Boot (BFF)** com a lógica de negócio protegida no **FastAPI (Python)** e ainda integrar tudo com um motor de IA local (**Ollama / LLaMA 3**) gerou desafios expressivos de rede e latência.
- O BFF precisa aguardar a resposta da LLM antes de encaminhar a requisição. Em um cenário real de alta volumetria, gargalos na porta 11434 (Ollama) ou na própria GPU geram estrangulamento da aplicação.

### 1.2. Falso-Positivos em Validações Estáticas vs Análise Contextual
- Depender somente de Expressões Regulares (`Regex`) causava o bloqueio de cargas de trabalho legítimas, dependendo dos caracteres enviados. 
- Transferir a responsabilidade total de Segurança para o LLM causaria tempo de processamento altíssimo (cada chamada demorando de 3 a 5 segundos). 
- A **solução** foi o balanceamento em multicamadas: Regex rápido na borda, DTOs nativos do Spring no meio, e a Inteligência Artificial apenas como verificação contextual profunda final (aliada ao sistema de Cache baseado em SHA-256).

### 1.3. Confiabilidade e Padronização de Respostas do LLM
LLMs são estocásticas (não determinísticas). Fazer um modelo como o LLaMA 3 responder estritamente um JSON parseável (ex: `{"seguro": true, "motivo": "..."}`) em 100% das vezes exigiu Engenharia de Prompts rígida (System Prompts). Se a IA resolvesse "tagarelar", o motor Java (Jackson/ObjectMapper) falharia no parse, quebrando o filtro da aplicação.

---

## 2. Por que certas categorias do OWASP Top 10 (2021) não se encaixam puramente no BFF?

A premissa da arquitetura de microsserviços e da Segurança em Nuvem é a **Responsabilidade Compartilhada**. Um BFF não é, e não deve tentar ser, a "bala de prata" para toda a segurança da empresa. Várias vulnerabilidades do OWASP existem em um escopo "acima" ou "ao redor" da aplicação.

### A06: Vulnerable and Outdated Components (Componentes com Vulnerabilidades Conhecidas)
**Onde a falha ocorre:** Ao utilizar pacotes no `pom.xml` (Java) ou `requirements.txt` (Python) que possuem um CVE (falha pública como o caso do *Log4Shell*).
**Por que não se resolve/testa rodando no BFF:** Não existe um "filtro" no código Java rodando em produção capaz de impedir a si mesmo de usar uma biblioteca desatualizada de PDF.
**Escopo Ideal:** Pipeline de Integração Contínua (CI/CD). Isso deve ser mitigado por ferramentas como *SonarQube*, *OWASP Dependency-Check*, *Snyk* ou *Dependabot*, que barram a compilação do projeto antes mesmo dele virar um `.jar` ou chegarção ambiente de testes.

### A08: Software and Data Integrity Failures (Parte de Infraestrutura/Software)
**Onde a falha ocorre:** Esta categoria abrange *Insecure Deserialization* e integridade interna (fator que mitiga-se com o nosso Cache Criptográfico SHA-256 em memória), mas a **outra metade** se refere fortemente à violação do pipeline de CI/CD (ex: atacante invade a conta do GitHub e envia código sem ser notado, ou troca a imagem Docker do repositório).
**Por que não se resolve puramente no BFF:** O BFF não pode auditar como ele mesmo foi compilado ou baixado. A garantia de "Software Integrity" depende de assinaturas de *commits*, verificação de assinatura digital das imagens Docker e esteiras rigorosas de DevSecOps.

### A09: Security Logging and Monitoring Failures (O Fator "Monitoramento Ativo")
**Onde a falha ocorre:** O sistema até escreve logs, mas quando há um ataque (ex: *Brute Force*), ninguém da equipe de infraestrutura olha para a tela preta do terminal, ou seja, faltam *Alertas Ativos*.
**Por que não se resolve puramente no BFF:** O nosso BFF **cobre o aspecto de Logging** de forma brilhante (gerando avisos no Console logando quem foi bloqueado). Porém, a "Falha de Monitoramento" não é culpa do código. Exige um SIEM externo acoplado e fora da aplicação (ex: *Splunk*, *Datadog*, *Grafana + Loki*), configurado para disparar mensagens no *WhatsApp / Slack* da equipe de Segurança Cibernética quando padrões anômalos de erros 403 / 500 ocorrem na rede.

### A05: Security Misconfiguration (A Vertente de Infraestrutura Cloud)
**Onde a falha ocorre:** Apesar de do BFF cobrir configurações de CORS fechadas e o mascaramento de logs e stack traces (resolvendo a vertente *App* da vulnerabilidade), o A05 é vasto. Engloba esquecer credenciais padrões de banco de dados e deixar portas `SSH (22)` abertas no servidor *AWS/Azure* para o mundo (0.0.0.0/0).
**Por que não se resolve puramente no BFF:** De nada adianta a aplicação barrar a nível JWT (`A01`), se a rede subjacente onde o Docker roda permitirão acesso direto ao Host (`EC2/Linux`). É uma limitação estrutural da camada de aplicação do Modelo OSI.

# BFF Securite Híbrido (Spring Boot + Ollama + Python)

Este projeto de Trabalho de Conclusão de Curso (TCC) demonstra um **BFF (Backend for Frontend)** projetado com uma arquitetura de segurança resiliente e híbrida. Desenvolvido em Java 17 com Spring Boot, ele atua como proxy para microsserviços em Python (FastAPI) e aplica conceitos do **OWASP Top 10** utilizando Inteligência Artificial (LLM) local e validações estáticas.

## 🎯 Objetivo Arquitetural

O objetivo central desta prova de conceito (PoC) é validar se a combinação de **validação estática tradicional** com a **análise léxica avançada de IA generativa (Ollama)** pode criar uma camada de segurança superior contra ataques em requisições HTTP (Payloads maliciosos, 0-days, exfiltração), tudo integrado num API Gateway/BFF sem perdas extremas de performance (usando cache).

## 🚀 Tecnologias Integradas

- **BFF (Gateway)**: Java 17 + Spring Boot 3.x
- **LLM Engine**: Ollama (`llama3.2:latest`) rodando localmente
- **Backend Real**: Python (FastAPI)
- **Cache**: Caffeine (Spring Cache local)
- **Swagger**: springdoc-openapi

---

## 🏗️ Como Funciona o Fluxo de Segurança (Pipeline)

1. Entrada da Requisição (REST).
2. **PayloadHijackerFilter**: Um filtro intercepta a chamada. Ele envolve o request de forma a ler todo o Payload JSON sem "consumir" o fluxo original (para que o Controller e o Backend Python ainda possam ler o body).
3. **Sensores de Ameaça**:
   - `StaticThreatDetector`: (Heurística O(1)) Regexp rápida identificando assinaturas muito óbvias de SQLi, XSS ou Command Injection para economizar recurso computacional da inteligência artificial.
   - `OllamaSecurityService`: Se a verificação estática aprovar, o JSON viaja para o Ollama local que analisa o payload sob a ótica do OWASP Top 10 (Injection, Logic Flaws, Mass Assignment) reportando com json (`{"seguro": boolean, "motivo": ""}`).
4. **Cache de Decisões**: Decisões do Ollama geram um `SHA-256(uri + body)` guardado no cache por 1 hora. Mesmos ataques no mesmo intervalo dão **Cache Hit** (instantâneo = Bloqueado/Aprovado).
5. **Encaminhamento**: O BFF orquestra o envio do JWT via clients (`AclPythonClient`) para o microsserviço Python FastAPI final.

---

## 🛡️ Status de Implementação: OWASP Top 10 (2021)

Aqui documentamos de forma transparente a avaliação de controles implantados contra as diretrizes do OWASP Top 10, demonstrando maturidade arquitetural e os próximos passos ideais (roadmap).

### ✅ O que o BFF já implementa forte:

* **A03 – Injection e A04 - Insecure Design**: Nível altíssimo de sucesso. O BFF junta as Bean Validations (Jakarta Validator com `@Valid`, `@DecimalMax` em `CreateAclContratoRequest`), análise estática tradicional no `StaticThreatDetector` e defesa de injeção heurística profunda via LLM `OllamaSecurityService`.
* **A02 – Cryptographic Failures**: Em processamento e trânsito (considerando ambiente local/PoC), o projeto ofusca e mascara chaves de segurança e *tokens* via filtro de logger (`PayloadHijackerFilter`), impedindo vazamento local de PII ou senhas não criptografadas no console.
* **A08 - Software and Data Integrity**: Criação de Assinaturas SHA-256 no Cache, asseverando estado limpo da requisição original contra colisões e falsificações na cadeia.
* **A10 - SSRF (Server-Side Request Forgery)**: Clients de saída rígidos. `AclPythonClient` tem URLs e Paths fixados previnindo o atacante de usar o BFF como pivot de rede interna.

---

### ⏳ O que Falta Implementar (Roadmap Priorizado)

Para que o projeto fique perfeito em conceito e execução profissional, estas são as tarefas pendentes de acordo com a prioridade:

#### 🔥 Prioridade 0 (Essencial para o BFF)
- **[A01] Enforcement de Controle de Acesso**: O `SecurityConfig.java` atual está em `.anyRequest().permitAll()`. O BFF precisa ser um "Gatekeeper" negando explicitamente acessos aninhados a `/api/v1/**` se não carregarem o token JWT válido no cabeçalho.
- **[A07] Validation Real de JWT**: Implementar parser/checagem mínima no pacote `auth` para atestar a assinatura do token antes de repassar para o Python.
- **[A05] CORS e Security Headers**: Integrar explicitamente ao Spring Security os Origins de CORS configurados nas `application.properties`.

#### 🟡 Prioridade 1 (Recomendado para impressionar a Banca)
- **[A09] Tracing Distribuído (X-Request-ID)**: Criar UUID de requisição no log do BFF e passar via Header HTTP Header no `AclPythonClient` para o FastAPI, correlacionando o log do BFF (Payload Seguro/Inseguro) e o de Negócio final no Python.
- **[A03] Proteção Completa GET / Query Params**: Expandir o pipeline de Defesa LLM e Estático para escanear `.getQueryString()` caso a API passe a ter GET com listagens e pesquisas ricas.

#### 🟢 Prioridade 2 (Nice-to-Have DevSecOps)
- **[A06] Dependabot/CVE Scan**: Implementar Plugins de Validação SBOM no Maven para checar libs antigas.

---

## 💻 Como Subir o Ambiente de Testes

1. Suba o Microsserviço Python em `http://localhost:8000`.
2. Inicie o sistema LLM:
   ```bash
   # Deve ter o model rodando na porta localhost:11434
   ollama run llama3.2:latest 
   ```
3. Inicialização no Raiz do BFF com Maven Wrapper:
   ```bash
   ./mvnw.cmd spring-boot:run
   ```
4. Verifique a tela interativa do Swagger OpenAPI do Sistema acessando:
   [http://localhost:8080/swagger-ui.html](http://localhost:8080/swagger-ui.html)

**Para instruções mais ricas de testes específicos de payload (como injetar falsificações e gerar ataques SQLi para avaliar bloqueio), confira o arquivo [TESTING_GUIDE.md](./TESTING_GUIDE.md).**

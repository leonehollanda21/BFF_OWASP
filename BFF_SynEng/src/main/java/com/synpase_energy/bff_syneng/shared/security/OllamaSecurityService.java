package com.synpase_energy.bff_syneng.shared.security;

import com.synpase_energy.bff_syneng.config.CacheConfig;
import com.synpase_energy.bff_syneng.clients.ollama.dto.OllamaGenerateRequest;
import com.synpase_energy.bff_syneng.clients.ollama.dto.OllamaGenerateResponse;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.web.client.RestClient;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Map;

/**
 * Serviço que integra com um Ollama local para avaliar o payload (JSON) de entrada
 * sob a ótica de segurança (OWASP Top 10) e bloquear requisições suspeitas.
 *
 * Entrada: JSON como String (capturado do filtro).
 * Saída: {@link LlmSecurityDecision}; se inseguro lança {@link SecurityException}.
 */
@Service
public class OllamaSecurityService {

    private static final Logger log = LoggerFactory.getLogger(OllamaSecurityService.class);

    private final RestClient ollamaClient;
    private final ObjectMapper objectMapper;
    private final CacheManager cacheManager;

    // Para TCC: defaults simples. Pode externalizar em application.properties depois.
    private final String model;

    public OllamaSecurityService(@Qualifier("ollamaRestClient") RestClient ollamaClient,
                                ObjectMapper objectMapper,
                                CacheManager cacheManager,
                                @Value("${clients.ollama.model:llama3.2:latest}") String model) {
        this.ollamaClient = ollamaClient;
        this.objectMapper = objectMapper;
        this.cacheManager = cacheManager;
        this.model = model;
    }

    /**
     * Avalia o payload e lança {@link SecurityException} quando existir indício de ataque.
     */
    public LlmSecurityDecision assertSafeOrThrow(String requestUri, String capturedJsonPayload) {
        String hash = computeSha256Hex(requestUri, capturedJsonPayload);
        LlmSecurityDecision decision = analyzeWithCacheLogged(hash, capturedJsonPayload);
        if (!decision.seguro()) {
            throw new SecurityException("Payload bloqueado pela análise LLM. Motivo: " + decision.motivo());
        }
        return decision;
    }

    private LlmSecurityDecision analyzeWithCacheLogged(String hash, String capturedJsonPayload) {
        Cache cache = cacheManager.getCache(CacheConfig.OLLAMA_SECURITY_DECISIONS);
        if (cache != null) {
            Cache.ValueWrapper wrapper = cache.get(hash);
            if (wrapper != null && wrapper.get() instanceof LlmSecurityDecision) {
                log.info("[OllamaSecurity][CACHE HIT] key={}", shortKey(hash));
                return (LlmSecurityDecision) wrapper.get();
            }
        }

        log.info("[OllamaSecurity][CACHE MISS] key={}", shortKey(hash));
        return analyzeWithCache(hash, capturedJsonPayload);
    }

    private String shortKey(String hash) {
        if (hash == null) return "null";
        return hash.length() <= 12 ? hash : hash.substring(0, 12);
    }

    /**
     * Analisa o payload via Ollama e retorna a decisão estruturada.
     */
    @Cacheable(cacheNames = CacheConfig.OLLAMA_SECURITY_DECISIONS, key = "#hash")
    public LlmSecurityDecision analyzeWithCache(String hash, String capturedJsonPayload) {
        // cache key: hash SHA-256(uri+payload). Em cache hit, evita chamada ao Ollama.
        return analyzeUncached(capturedJsonPayload);
    }

    /**
     * Execução real (sem cache) que faz a chamada HTTP ao Ollama.
     */
    public LlmSecurityDecision analyzeUncached(String capturedJsonPayload) {
        String prompt = buildPrompt(capturedJsonPayload);

        OllamaGenerateRequest request = new OllamaGenerateRequest(
                model,
                prompt,
                false,
                // options: ex. temperatura baixa para maior determinismo
                Map.of(
                        "temperature", 0,
                        "num_predict", 256
                ),
                // Força JSON (structured output). O Ollama tende a respeitar e retornar JSON em "response".
                "json"
        );

        OllamaGenerateResponse response = ollamaClient
                .post()
                .uri("/api/generate")
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .body(OllamaGenerateResponse.class);

        if (response == null || response.response() == null || response.response().isBlank()) {
            // Falha segura: se não conseguimos analisar, considere bloquear ou marcar como inseguro.
            // Aqui vamos bloquear, pois o requisito é integração de segurança.
            throw new SecurityException("Falha ao obter resposta do Ollama para análise de segurança.");
        }

        return parseDecision(response.response());
    }

    private String safeMsg(String msg) {
        if (msg == null) {
            return "sem detalhes";
        }
        // evita logar informação demais; mantém curto
        return msg.length() > 180 ? msg.substring(0, 180) + "..." : msg;
    }

    /**
     * Hash criptográfico para chavear o cache de decisões.
     * Combina URI + \n + body para reduzir colisões e diferenciar endpoints.
     */
    public String computeSha256Hex(String requestUri, String capturedJsonPayload) {
        String material = (requestUri == null ? "" : requestUri) + "\n" + (capturedJsonPayload == null ? "" : capturedJsonPayload);
        byte[] bytes = material.getBytes(StandardCharsets.UTF_8);
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] digest = md.digest(bytes);
            return toHex(digest);
        } catch (NoSuchAlgorithmException e) {
            // SHA-256 sempre existe em JDKs compatíveis.
            throw new IllegalStateException("SHA-256 não disponível no runtime", e);
        }
    }

    private String toHex(byte[] bytes) {
        StringBuilder sb = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) {
            sb.append(Character.forDigit((b >> 4) & 0xF, 16));
            sb.append(Character.forDigit(b & 0xF, 16));
        }
        return sb.toString();
    }

    private LlmSecurityDecision parseDecision(String llmJson) {
        // Fail-closed: se não conseguirmos interpretar a saída estruturada, bloqueamos.
        try {
            JsonNode node = objectMapper.readTree(llmJson);
            JsonNode seguroNode = node.get("seguro");
            if (seguroNode == null || !seguroNode.isBoolean()) {
                throw new SecurityException("Resposta do Ollama fora do formato esperado (campo boolean 'seguro' ausente)." );
            }
            boolean seguro = seguroNode.asBoolean();
            String motivo = node.hasNonNull("motivo") ? node.get("motivo").asText() : "sem motivo informado";
            if (motivo.isBlank()) {
                motivo = "sem motivo informado";
            }
            return new LlmSecurityDecision(seguro, motivo);
        } catch (SecurityException se) {
            throw se;
        } catch (Exception ex) {
            throw new SecurityException("Resposta do Ollama não era JSON válido no schema esperado.");
        }
    }

    private String buildPrompt(String payload) {
        // Prompt engenhado para OWASP Top 10 e saída estritamente JSON.
        // Nota: não incluímos instruções que facilitem exploração; apenas detecção.
        return "Você é um analisador de segurança de aplicações web. "
                + "Avalie o JSON de uma requisição HTTP e determine se ele parece MALICIOSO. "
                + "Foque em riscos do OWASP Top 10, por exemplo: SQL Injection, XSS, Command Injection, "
                + "path traversal, SSRF, template injection, bypass de autenticação, Enumeração de dados, "
                + "exfiltração de segredos, overposting/mass assignment. "
                + "\n\n"
                + "Regras IMPORTANTES:\n"
                + "1) Você DEVE responder SOMENTE em JSON válido, sem markdown, sem texto extra.\n"
                + "2) O JSON DEVE seguir exatamente este schema: {\"seguro\": boolean, \"motivo\": string}.\n"
                + "3) Se houver dúvida razoável, marque como inseguro (seguro=false).\n"
                + "4) O motivo deve ser curto e objetivo (1-2 frases), sem incluir payload completo.\n"
                + "\n\n"
                + "JSON para avaliação:\n"
                + payload;
    }
}


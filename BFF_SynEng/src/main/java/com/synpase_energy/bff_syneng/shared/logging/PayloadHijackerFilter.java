package com.synpase_energy.bff_syneng.shared.logging;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.web.filter.OncePerRequestFilter;

import com.synpase_energy.bff_syneng.shared.security.OllamaSecurityService;
import com.synpase_energy.bff_syneng.shared.security.StaticThreatDetector;

import java.io.IOException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.List;

/**
 * Filtro global que "sequestra" (observa) o payload JSON de requisições POST/PUT/PATCH,
 * sem consumir o InputStream para que Controllers continuem recebendo o body normalmente.
 *
 * Implementação:
 * - envolve o request com {@link CachedBodyHttpServletRequest} (ContentCachingRequestWrapper)
 * - delega para o restante do chain
 * - após o chain, lê o cache e imprime no console
 */
public class PayloadHijackerFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger(PayloadHijackerFilter.class);

    private static final List<String> SENSITIVE_KEYS = List.of(
            "senha",
            "password",
            "access_token",
            "refresh_token",
            "token",
            "authorization"
    );

    private final int maxPayloadChars;
    private final OllamaSecurityService ollamaSecurityService;
    private final boolean ollamaEnabled;
    private final boolean ollamaFailOpen;

    public PayloadHijackerFilter(int maxPayloadChars,
                                 OllamaSecurityService ollamaSecurityService,
                                 boolean ollamaEnabled,
                                 boolean ollamaFailOpen) {
        this.maxPayloadChars = maxPayloadChars;
        this.ollamaSecurityService = ollamaSecurityService;
        this.ollamaEnabled = ollamaEnabled;
        this.ollamaFailOpen = ollamaFailOpen;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        // Evita logar endpoints comuns de infra (pode ajustar depois via properties)
        String uri = request.getRequestURI();
        return uri.startsWith("/actuator")
                || uri.startsWith("/v3/api-docs")
                || uri.startsWith("/swagger")
                || uri.startsWith("/swagger-ui");
    }

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain) throws ServletException, IOException {

        if (!isBodyLoggable(request)) {
            filterChain.doFilter(request, response);
            return;
        }

        CachedBodyHttpServletRequest wrapped = new CachedBodyHttpServletRequest(request);

        // Agora é seguro ler ANTES do controller, pois o wrapper reexpõe o body.
        // Assim conseguimos bloquear de verdade (antes de chamar o backend).
        String body = extractBody(wrapped);
        if (body != null && !body.isBlank()) {
            logRequestBody(wrapped, body);

            // 0) Bloqueio determinístico (OWASP) para padrões óbvios (evita depender da LLM)
            var verdict = StaticThreatDetector.analyze(body);
            if (verdict.block()) {
                throw new SecurityException(verdict.reason());
            }

            if (ollamaEnabled) {
                try {
                    ollamaSecurityService.assertSafeOrThrow(wrapped.getRequestURI(), body);
                } catch (Exception ex) {
                    if (ollamaFailOpen && isConnectivityException(ex)) {
                        log.warn("[OllamaSecurity] indisponível; seguindo por fail-open. uri={} cause={}",
                                wrapped.getRequestURI(), ex.getClass().getSimpleName());
                    } else {
                        throw ex;
                    }
                }
            }
        }

        // Deixa o fluxo normal acontecer.
        filterChain.doFilter(wrapped, response);
    }

    private boolean isBodyLoggable(HttpServletRequest request) {
        String method = request.getMethod();
        if (!("POST".equalsIgnoreCase(method) || "PUT".equalsIgnoreCase(method) || "PATCH".equalsIgnoreCase(method))) {
            return false;
        }

        String contentType = request.getContentType();
        if (contentType == null) {
            return false;
        }

        // Não logar multipart/binary por segurança e performance.
        if (contentType.toLowerCase().startsWith(MediaType.MULTIPART_FORM_DATA_VALUE)
                || contentType.toLowerCase().startsWith(MediaType.APPLICATION_OCTET_STREAM_VALUE)) {
            return false;
        }

        // aceita application/json, application/*+json, etc.
        return contentType.toLowerCase().contains(MediaType.APPLICATION_JSON_VALUE)
                || contentType.toLowerCase().contains("+json");
    }

    private String extractBody(CachedBodyHttpServletRequest request) {
        byte[] content = request.getContentAsByteArray();
        if (content == null || content.length == 0) {
            return null;
        }

        Charset charset = resolveCharset(request.getCharacterEncoding());
        String body = new String(content, charset);
        return body.replaceAll("\\s+", " ").trim();
    }

    private void logRequestBody(CachedBodyHttpServletRequest request, String body) {
        String printable = maskSensitiveFields(body);
        if (maxPayloadChars > 0 && printable.length() > maxPayloadChars) {
            printable = printable.substring(0, maxPayloadChars) + "... (truncated)";
        }

        log.info("[PayloadHijacker] {} {} payload={}", request.getMethod(), request.getRequestURI(), printable);
    }

    private String maskSensitiveFields(String jsonLike) {
        String masked = jsonLike;
        for (String key : SENSITIVE_KEYS) {
            // cobre: "key":"value" e "key": "value"
            masked = masked.replaceAll("(?i)\\\"" + key + "\\\"\\s*:\\s*\\\"[^\\\"]*\\\"", "\"" + key + "\":\"***\"");
        }
        return masked;
    }

    private boolean isConnectivityException(Throwable ex) {
        Throwable cur = ex;
        while (cur != null) {
            String name = cur.getClass().getName();
            if (name.contains("ResourceAccessException") || name.contains("ConnectException") || name.contains("UnknownHost")) {
                return true;
            }
            cur = cur.getCause();
        }
        return false;
    }

    private Charset resolveCharset(String encoding) {
        if (encoding == null || encoding.isBlank()) {
            return StandardCharsets.UTF_8;
        }
        try {
            return Charset.forName(encoding);
        } catch (Exception ignored) {
            return StandardCharsets.UTF_8;
        }
    }
}


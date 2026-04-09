package com.synpase_energy.bff_syneng.clients.acl;

import com.synpase_energy.bff_syneng.clients.acl.dto.AclContratoRequest;
import com.synpase_energy.bff_syneng.clients.acl.dto.AclContratoResponse;
import org.springframework.http.MediaType;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.RestClient;

import java.util.Locale;

/**
 * Cliente HTTP para o microsserviço Python (ACL) em http://localhost:8000.
 *
 * Mantemos o client em "clients" para separar integrações outbound do core do BFF.
 */
public class AclPythonClient {

    private final RestClient restClient;

    public AclPythonClient(RestClient restClient) {
        this.restClient = restClient;
    }

    /**
     * Faz a chamada ao serviço Python.
     */
    public AclContratoResponse criarContratoAcl(String authorization, AclContratoRequest request) {
        String normalizedAuth = normalizeBearer(authorization);

        try {
            logOutbound("POST", "/api/contratos-acl/", normalizedAuth);

            var spec = restClient
                    .post()
                    .uri("/api/contratos-acl/")
                    .contentType(MediaType.APPLICATION_JSON);

            // Evita hop-by-hop headers (se algum dia alguém tentar repassar do inbound).
            spec = spec.header("Connection", "close");

            if (normalizedAuth != null) {
                spec = spec.header("Authorization", normalizedAuth);
            }

            AclContratoResponse response = spec
                    .body(request)
                    .retrieve()
                    .body(AclContratoResponse.class);

            logOutboundResult("POST", "/api/contratos-acl/", "success");
            return response;
        } catch (HttpStatusCodeException ex) {
            // Repassa o status e body original do backend (FastAPI) para o caller.
            // Isso evita transformar 401/403/422 em 500 genérico.
            logOutboundResult("POST", "/api/contratos-acl/", "error status=" + ex.getStatusCode().value());
            throw ex;
        }
    }

    private String normalizeBearer(String authorization) {
        if (authorization == null) {
            return null;
        }
        String trimmed = authorization.trim();
        if (trimmed.isBlank()) {
            return null;
        }
        // Se vier só o JWT (sem Bearer), normaliza.
        if (!trimmed.toLowerCase(Locale.ROOT).startsWith("bearer ")) {
            return "Bearer " + trimmed;
        }
        return trimmed;
    }

    private void logOutbound(String method, String path, String authorization) {
        // Log seguro: NÃO imprime o token.
        int tokenLen = (authorization == null) ? 0 : Math.max(0, authorization.length() - "Bearer ".length());
        System.out.println("[AclPythonClient] outbound " + method + " " + path + " authPresent=" + (authorization != null) + " tokenLen=" + tokenLen);
    }

    private void logOutboundResult(String method, String path, String result) {
        System.out.println("[AclPythonClient] outbound " + method + " " + path + " -> " + result);
    }
}


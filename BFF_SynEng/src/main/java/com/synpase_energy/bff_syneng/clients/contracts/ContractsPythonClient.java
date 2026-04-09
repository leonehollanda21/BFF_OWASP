package com.synpase_energy.bff_syneng.clients.contracts;

import org.springframework.web.client.RestClient;

import java.util.Locale;

/**
 * Cliente HTTP para endpoints de contratos no microsserviço Python/FastAPI.
 */
public class ContractsPythonClient {

    private final RestClient restClient;

    public ContractsPythonClient(RestClient restClient) {
        this.restClient = restClient;
    }

    /**
     * GET /api/contratos
     *
     * Retorna o JSON bruto (lista) para o BFF repassar (ou mapear em DTO depois).
     */
    public String listarContratosRaw(String authorization) {
        String normalizedAuth = normalizeBearer(authorization);

        var spec = restClient
                .get()
                .uri("/api/contratos/");

        if (normalizedAuth != null) {
            spec = spec.header("Authorization", normalizedAuth);
        }

        return spec
                .retrieve()
                .body(String.class);
    }

    private String normalizeBearer(String authorization) {
        if (authorization == null) {
            return null;
        }
        String trimmed = authorization.trim();
        if (trimmed.isBlank()) {
            return null;
        }
        if (!trimmed.toLowerCase(Locale.ROOT).startsWith("bearer ")) {
            return "Bearer " + trimmed;
        }
        return trimmed;
    }
}


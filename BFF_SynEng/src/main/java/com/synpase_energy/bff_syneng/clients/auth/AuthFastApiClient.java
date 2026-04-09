package com.synpase_energy.bff_syneng.clients.auth;

import com.synpase_energy.bff_syneng.clients.auth.dto.LoginRequest;
import com.synpase_energy.bff_syneng.clients.auth.dto.LoginResponse;
import org.springframework.http.MediaType;
import org.springframework.web.client.RestClient;

/**
 * Cliente HTTP para autenticação no backend FastAPI.
 *
 * Endpoint alvo (FastAPI): POST /api/usuarios/login
 */
public class AuthFastApiClient {

    private final RestClient restClient;

    public AuthFastApiClient(RestClient restClient) {
        this.restClient = restClient;
    }

    public LoginResponse login(LoginRequest request) {
        return restClient
                .post()
                .uri("/api/usuarios/login")
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .body(LoginResponse.class);
    }
}


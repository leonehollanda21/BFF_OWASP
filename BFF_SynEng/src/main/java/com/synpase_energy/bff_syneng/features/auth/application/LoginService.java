package com.synpase_energy.bff_syneng.features.auth.application;

import com.synpase_energy.bff_syneng.clients.auth.AuthFastApiClient;
import com.synpase_energy.bff_syneng.clients.auth.dto.LoginRequest;
import com.synpase_energy.bff_syneng.clients.auth.dto.LoginResponse;
import com.synpase_energy.bff_syneng.shared.security.BruteForceProtectionService;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;

@Service
public class LoginService {

    private final AuthFastApiClient authFastApiClient;
    private final BruteForceProtectionService bruteForceProtectionService;

    public LoginService(AuthFastApiClient authFastApiClient, BruteForceProtectionService bruteForceProtectionService) {
        this.authFastApiClient = authFastApiClient;
        this.bruteForceProtectionService = bruteForceProtectionService;
    }

    public LoginResponse login(LoginRequest request) {
        String userKey = request.email();

        // 1. Verifica se está bloqueado por força bruta
        if (bruteForceProtectionService.isBlocked(userKey)) {
            throw new ResponseStatusException(
                    HttpStatus.TOO_MANY_REQUESTS, 
                    "Sua conta foi bloqueada temporariamente devido a sucessivas falhas de login. Tente novamente mais tarde."
            );
        }

        try {
            // 2. Tenta fazer o login no backend
            LoginResponse response = authFastApiClient.login(request);
            
            // 3. Se passou sem erros, zera as tentativas falhas no cache
            bruteForceProtectionService.loginSucceeded(userKey);
            return response;
            
        } catch (RestClientResponseException ex) {
            // Se o FastAPI retornar erro 400 ou 401 (Credenciais inválidas)
            if (ex.getStatusCode() == HttpStatus.UNAUTHORIZED || ex.getStatusCode() == HttpStatus.BAD_REQUEST) {
                bruteForceProtectionService.loginFailed(userKey);
            }
            throw ex;
        }
    }
}


package com.synpase_energy.bff_syneng.features.auth.api;

import com.synpase_energy.bff_syneng.clients.auth.dto.LoginRequest;
import com.synpase_energy.bff_syneng.clients.auth.dto.LoginResponse;
import com.synpase_energy.bff_syneng.features.auth.application.LoginService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api")
@Tag(name = "Auth")
public class AuthController {

    private final LoginService loginService;

    public AuthController(LoginService loginService) {
        this.loginService = loginService;
    }

    @PostMapping("/usuarios/login")
    @Operation(summary = "Login (proxy do FastAPI)", description = "Encaminha as credenciais para o backend FastAPI e devolve o JWT.")
    public LoginResponse login(@Valid @RequestBody LoginRequest request) {
        return loginService.login(request);
    }
}


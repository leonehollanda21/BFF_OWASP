package com.synpase_energy.bff_syneng.clients.auth.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record LoginRequest(
        @JsonProperty("email")
        @NotBlank(message = "email é obrigatório")
        @Email(message = "email inválido")
        String email,

        @JsonProperty("senha")
        @NotBlank(message = "senha é obrigatória")
        @Size(min = 4, max = 128, message = "senha deve ter entre 4 e 128 caracteres")
        String senha
) {
}


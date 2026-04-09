package com.synpase_energy.bff_syneng.clients.auth.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

public record LoginResponse(
        @JsonProperty("access_token") String accessToken,
        @JsonProperty("token_type") String tokenType,
        @JsonProperty("perfil") String perfil,
        @JsonProperty("nome") String nome
) {
}


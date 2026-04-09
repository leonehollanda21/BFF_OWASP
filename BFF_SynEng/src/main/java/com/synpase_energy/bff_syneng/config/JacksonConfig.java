package com.synpase_energy.bff_syneng.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Fallback explícito para garantir que exista um {@link ObjectMapper} no contexto.
 *
 * Em cenários onde a autoconfiguração do Jackson estiver desabilitada/ausente,
 * esse bean evita falhas de wiring (ex.: {@code OllamaSecurityService}).
 */
@Configuration
public class JacksonConfig {

    @Bean
    public ObjectMapper objectMapper() {
        return new ObjectMapper();
    }
}


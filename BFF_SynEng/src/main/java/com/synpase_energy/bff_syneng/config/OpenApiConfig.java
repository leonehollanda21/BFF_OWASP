package com.synpase_energy.bff_syneng.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.info.License;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class OpenApiConfig {

    public static final String SECURITY_SCHEME_NAME = "bearerAuth";

    @Bean
    public OpenAPI bffSynEngOpenApi() {
        return new OpenAPI()
                .info(new Info()
                        .title("BFF_SynEng")
                        .description("BFF (Spring Boot) para orquestração e segurança híbrida (validação estática + LLM/Ollama + cache de decisões).")
                        .version("v1")
                        .license(new License().name("Proprietary / Academic")))
                // habilita botão "Authorize" no Swagger UI e envia Authorization: Bearer <token>
                .addSecurityItem(new SecurityRequirement().addList(SECURITY_SCHEME_NAME))
                .components(new Components().addSecuritySchemes(
                        SECURITY_SCHEME_NAME,
                        new SecurityScheme()
                                .name("Authorization")
                                .type(SecurityScheme.Type.HTTP)
                                .scheme("bearer")
                                .bearerFormat("JWT")
                ));
    }
}


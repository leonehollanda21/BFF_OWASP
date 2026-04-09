package com.synpase_energy.bff_syneng.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.web.SecurityFilterChain;

/**
 * Baseline de hardening OWASP via Spring Security.
 *
 * Obs: ainda não estamos validando JWT no BFF (ele atua como proxy e repassa o token).
 * Mesmo assim, vale ter Security ativo para headers, CSRF (API stateless) e reduzir superfície.
 */
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    private final com.synpase_energy.bff_syneng.shared.security.JwtAuthFilter jwtAuthFilter;

    public SecurityConfig(com.synpase_energy.bff_syneng.shared.security.JwtAuthFilter jwtAuthFilter) {
        this.jwtAuthFilter = jwtAuthFilter;
    }

    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
        http
                .csrf(csrf -> csrf.disable())
                .sessionManagement(sm -> sm.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
                .authorizeHttpRequests(auth -> auth
                        .requestMatchers(
                                "/swagger-ui.html",
                                "/swagger-ui/**",
                                "/v3/api-docs/**",
                                "/actuator/**",
                                "/api/usuarios/login")
                        .permitAll()
                        .requestMatchers("/api/v1/**").authenticated() // Gatekeeper ativado (deny explícito se sem JWT)
                        .anyRequest().denyAll() // Padrao deny-all exigido na arquitetura segura
                )
                // Injeta o filtro JWT antes do filtro padrao de autenticação do Spring
                .addFilterBefore(jwtAuthFilter, org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter.class);

        // Headers de segurança básicos
        http.headers(headers -> headers
                .contentSecurityPolicy(csp -> csp.policyDirectives("default-src 'self'") )
                .frameOptions(fo -> fo.deny())
        );

        return http.build();
    }
}


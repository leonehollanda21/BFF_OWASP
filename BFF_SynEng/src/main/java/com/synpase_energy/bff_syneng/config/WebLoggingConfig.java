package com.synpase_energy.bff_syneng.config;

import com.synpase_energy.bff_syneng.shared.logging.PayloadHijackerFilter;
import com.synpase_energy.bff_syneng.shared.security.OllamaSecurityService;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.beans.factory.annotation.Value;

@Configuration
public class WebLoggingConfig {

    @Bean
    public FilterRegistrationBean<PayloadHijackerFilter> payloadHijackerFilterRegistration(
            OllamaSecurityService ollamaSecurityService,
            @Value("${security.ollama.enabled:true}") boolean ollamaEnabled,
            @Value("${security.ollama.fail-open:true}") boolean ollamaFailOpen
    ) {
        FilterRegistrationBean<PayloadHijackerFilter> registration = new FilterRegistrationBean<>();

        // Ajuste o limite conforme necessidade (evita logs gigantes)
        registration.setFilter(new PayloadHijackerFilter(10_000, ollamaSecurityService, ollamaEnabled, ollamaFailOpen));
        registration.addUrlPatterns("/*");
        // Rodar cedo o suficiente; se futuramente adicionar Spring Security,
        // avalie se quer rodar antes/depois dependendo do caso.
        registration.setOrder(Ordered.HIGHEST_PRECEDENCE + 20);

        return registration;
    }
}


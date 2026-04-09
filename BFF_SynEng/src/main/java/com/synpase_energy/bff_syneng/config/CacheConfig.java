package com.synpase_energy.bff_syneng.config;

import com.github.benmanes.caffeine.cache.Caffeine;
import org.springframework.cache.CacheManager;
import org.springframework.cache.annotation.EnableCaching;
import org.springframework.cache.caffeine.CaffeineCacheManager;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.time.Duration;

@EnableCaching
@Configuration
public class CacheConfig {

    /** Cache para decisões de segurança da LLM (key = SHA-256(uri + body)). */
    public static final String OLLAMA_SECURITY_DECISIONS = "ollamaSecurityDecisions";

    @Bean
    public CacheManager cacheManager() {
        CaffeineCacheManager manager = new CaffeineCacheManager(OLLAMA_SECURITY_DECISIONS);
        manager.setCaffeine(
                Caffeine.newBuilder()
                        .expireAfterWrite(Duration.ofHours(1))
                        .maximumSize(50_000)
        );
        return manager;
    }
}


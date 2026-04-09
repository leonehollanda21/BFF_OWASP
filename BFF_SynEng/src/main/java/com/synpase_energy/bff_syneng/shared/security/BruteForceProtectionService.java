package com.synpase_energy.bff_syneng.shared.security;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Serviço de proteção contra Força Bruta (OWASP A07: Identification and Authentication Failures).
 * Limita o número de tentativas de login por email.
 */
@Service
public class BruteForceProtectionService {

    private static final Logger logger = LoggerFactory.getLogger(BruteForceProtectionService.class);
    
    private final int MAX_ATTEMPT = 5;
    private final int BLOCK_DURATION_MINUTES = 15;

    // Mapa que guarda o número de tentativas falhas: chave=email, valor=contador
    private final ConcurrentHashMap<String, Integer> attemptsCache = new ConcurrentHashMap<>();
    
    // Mapa que guarda os e-mails bloqueados e o horário em que o bloqueio expira: chave=email, valor=expiração
    private final ConcurrentHashMap<String, LocalDateTime> blockedAccounts = new ConcurrentHashMap<>();

    public void loginSucceeded(String key) {
        attemptsCache.remove(key);
        blockedAccounts.remove(key);
    }

    public void loginFailed(String key) {
        int attempts = attemptsCache.getOrDefault(key, 0);
        attempts++;
        attemptsCache.put(key, attempts);

        if (attempts >= MAX_ATTEMPT) {
            blockedAccounts.put(key, LocalDateTime.now().plusMinutes(BLOCK_DURATION_MINUTES));
            logger.warn("[BruteForceProtection] Bloqueando temporariamente conta/email: {} por exceder {} tentativas de login.", key, MAX_ATTEMPT);
        }
    }

    public boolean isBlocked(String key) {
        if (!blockedAccounts.containsKey(key)) {
            return false;
        }
        
        LocalDateTime lockedAt = blockedAccounts.get(key);
        if (LocalDateTime.now().isAfter(lockedAt)) {
            // Tempo de bloqueio já passou, podemos liberar
            blockedAccounts.remove(key);
            attemptsCache.remove(key);
            return false;
        }
        
        return true;
    }
}

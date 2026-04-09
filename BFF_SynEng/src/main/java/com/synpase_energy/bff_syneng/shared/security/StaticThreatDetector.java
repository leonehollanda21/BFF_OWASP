package com.synpase_energy.bff_syneng.shared.security;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

/**
 * Detecção estática (barata) de payloads obviamente maliciosos.
 *
 * Isso complementa o Ollama: bloqueia ataques triviais em O(1), reduz latência,
 * e dá previsibilidade para demos/testes do TCC.
 */
public final class StaticThreatDetector {

    private StaticThreatDetector() {
    }

    private static final List<Rule> RULES = List.of(
            new Rule("SQLI_OR_TRUE", Pattern.compile("(?i)\\b(or)\\s+\\d+=\\d+\\b")),
            new Rule("SQLI_DROP_TABLE", Pattern.compile("(?i)\\bdrop\\s+table\\b")),
            new Rule("SQLI_UNION_SELECT", Pattern.compile("(?i)\\bunion\\s+select\\b")),
            new Rule("SQL_COMMENT", Pattern.compile("(--|/\\*|\\*/|#)")),
            new Rule("XSS_SCRIPT", Pattern.compile("(?i)<\\s*script\\b")),
            new Rule("XSS_ON_EVENT", Pattern.compile("(?i)onerror\\s*=|onload\\s*=")),
            new Rule("CMD_INJECTION", Pattern.compile("(?i)(;\\s*(rm\\s+-rf|powershell|cmd\\.exe|bash|sh)\\b)|(&&|\\|\\|)"))
    );

    public static StaticThreatVerdict analyze(String payload) {
        if (payload == null || payload.isBlank()) {
            return StaticThreatVerdict.safe();
        }

        String p = payload;
        List<String> hits = new ArrayList<>();
        for (Rule r : RULES) {
            if (r.pattern.matcher(p).find()) {
                hits.add(r.name);
            }
        }

        if (hits.isEmpty()) {
            return StaticThreatVerdict.safe();
        }
        return StaticThreatVerdict.block("Detectado padrão suspeito: " + String.join(", ", hits));
    }

    private record Rule(String name, Pattern pattern) {
    }

    public record StaticThreatVerdict(boolean block, String reason) {
        public static StaticThreatVerdict safe() {
            return new StaticThreatVerdict(false, null);
        }

        public static StaticThreatVerdict block(String reason) {
            return new StaticThreatVerdict(true, reason);
        }
    }
}


package com.synpase_energy.bff_syneng.clients.ollama.dto;

import java.util.Map;

/**
 * Contrato mínimo para POST http://localhost:11434/api/generate.
 *
 * Docs: https://github.com/ollama/ollama/blob/main/docs/api.md
 */
public record OllamaGenerateRequest(
        String model,
        String prompt,
        boolean stream,
        Map<String, Object> options,
        String format
) {
}


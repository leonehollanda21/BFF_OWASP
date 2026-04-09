package com.synpase_energy.bff_syneng.clients.ollama.dto;

/**
 * Resposta do /api/generate (quando stream=false).
 */
public record OllamaGenerateResponse(
        String model,
        String response,
        boolean done
) {
}


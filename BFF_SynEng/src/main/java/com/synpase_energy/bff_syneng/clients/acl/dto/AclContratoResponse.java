package com.synpase_energy.bff_syneng.clients.acl.dto;

import java.util.Map;

/**
 * Resposta vinda do microsserviço Python.
 *
 * Como o contrato do Python pode variar, deixamos um corpo flexível.
 * Se você já tiver o schema exato, podemos tipar fortemente depois.
 */
public record AclContratoResponse(
        String status,
        String message,
        Map<String, Object> data
) {
}


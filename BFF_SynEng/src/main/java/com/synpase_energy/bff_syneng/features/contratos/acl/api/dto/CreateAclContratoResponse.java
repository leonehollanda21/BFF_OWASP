package com.synpase_energy.bff_syneng.features.contratos.acl.api.dto;

import java.util.Map;

public record CreateAclContratoResponse(
        String status,
        String message,
        Map<String, Object> data
) {
}


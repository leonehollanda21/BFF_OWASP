package com.synpase_energy.bff_syneng.features.contratos.acl.api;

import com.synpase_energy.bff_syneng.features.contratos.acl.api.dto.CreateAclContratoRequest;
import com.synpase_energy.bff_syneng.features.contratos.acl.api.dto.CreateAclContratoResponse;
import com.synpase_energy.bff_syneng.features.contratos.acl.application.CreateAclContratoService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/contratos/acl")
@Tag(name = "Contratos (ACL)", description = "Operacoes do BFF para contratos do Mercado Livre (ACL)")
public class ContratosAclController {

    private final CreateAclContratoService service;

    public ContratosAclController(CreateAclContratoService service) {
        this.service = service;
    }

    @PostMapping(consumes = MediaType.APPLICATION_JSON_VALUE, produces = MediaType.APPLICATION_JSON_VALUE)
    @Operation(summary = "Criar contrato ACL", description = "Recebe o JSON do contrato ACL, aplica pipeline de seguranca e orquestra a chamada ao microsservico Python.")
    public ResponseEntity<CreateAclContratoResponse> criar(
            @RequestHeader(name = "Authorization", required = false) String authorization,
            @Valid @RequestBody CreateAclContratoRequest request
    ) {
        var result = service.execute(authorization, request);
        return ResponseEntity.status(201)
                .body(new CreateAclContratoResponse(result.status(), result.message(), result.data()));
    }
}


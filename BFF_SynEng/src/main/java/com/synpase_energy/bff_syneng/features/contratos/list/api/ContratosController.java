package com.synpase_energy.bff_syneng.features.contratos.list.api;

import com.synpase_energy.bff_syneng.features.contratos.list.application.ListContratosService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/contratos")
@Tag(name = "Contratos", description = "Operacoes do BFF para listagem/gestao de contratos")
public class ContratosController {

    private final ListContratosService listContratosService;

    public ContratosController(ListContratosService listContratosService) {
        this.listContratosService = listContratosService;
    }

    @GetMapping(path = "/", produces = MediaType.APPLICATION_JSON_VALUE)
    @Operation(summary = "Listar contratos", description = "Encaminha para o backend Python e retorna a lista para a tabela de gestao.")
    public ResponseEntity<String> listar(
            @RequestHeader(name = "Authorization", required = false) String authorization
    ) {
        String body = listContratosService.execute(authorization);
        return ResponseEntity.ok(body);
    }
}


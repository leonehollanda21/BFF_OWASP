package com.synpase_energy.bff_syneng.features.contratos.acl.application;

import com.synpase_energy.bff_syneng.clients.acl.AclPythonClient;
import com.synpase_energy.bff_syneng.clients.acl.dto.AclContratoRequest;
import com.synpase_energy.bff_syneng.clients.acl.dto.AclContratoResponse;
import com.synpase_energy.bff_syneng.features.contratos.acl.api.dto.CreateAclContratoRequest;
import org.springframework.stereotype.Service;

@Service
public class CreateAclContratoService {

    private final AclPythonClient aclPythonClient;

    public CreateAclContratoService(AclPythonClient aclPythonClient) {
        this.aclPythonClient = aclPythonClient;
    }

    public AclContratoResponse execute(String authorization, CreateAclContratoRequest request) {
        // Ponto de normalização do BFF:
        // - aqui podemos setar defaults, validar ranges e/ou traduzir enums se necessário.
        // - por enquanto, só repassamos no formato que o backend Python espera.

        AclContratoRequest pythonRequest = new AclContratoRequest(
                request.unidade_id(),
                request.fornecedor_id(),
                request.data_inicio(),
                request.data_fim(),
                request.volume_mensal_mwh(),
                request.preco_mwh(),
                request.flexibilidade_min(),
                request.flexibilidade_max(),
                request.fonte_energia(),
                request.indexador_reajuste(),
                request.sazonalizacao_q1(),
                request.sazonalizacao_q2(),
                request.sazonalizacao_q3(),
                request.sazonalizacao_q4()
        );

        return aclPythonClient.criarContratoAcl(authorization, pythonRequest);
    }
}


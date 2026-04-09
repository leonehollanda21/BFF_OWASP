package com.synpase_energy.bff_syneng.features.contratos.list.application;

import com.synpase_energy.bff_syneng.clients.contracts.ContractsPythonClient;
import org.springframework.stereotype.Service;

@Service
public class ListContratosService {

    private final ContractsPythonClient contractsPythonClient;

    public ListContratosService(ContractsPythonClient contractsPythonClient) {
        this.contractsPythonClient = contractsPythonClient;
    }

    public String execute(String authorization) {
        return contractsPythonClient.listarContratosRaw(authorization);
    }
}


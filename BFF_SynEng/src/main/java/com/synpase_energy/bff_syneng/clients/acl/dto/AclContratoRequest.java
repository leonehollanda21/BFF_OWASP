package com.synpase_energy.bff_syneng.clients.acl.dto;

import java.math.BigDecimal;
import java.time.LocalDate;

/**
 * Payload enviado para o microsserviço Python.
 *
 * Mantemos este contrato separado do DTO inbound do BFF para permitir
 * que o BFF faça adaptações/normalizações sem "vazar" detalhes upstream.
 */
public record AclContratoRequest(
        Long unidade_id,
        Long fornecedor_id,
        LocalDate data_inicio,
        LocalDate data_fim,
        BigDecimal volume_mensal_mwh,
        BigDecimal preco_mwh,
        BigDecimal flexibilidade_min,
        BigDecimal flexibilidade_max,
        String fonte_energia,
        String indexador_reajuste,
        BigDecimal sazonalizacao_q1,
        BigDecimal sazonalizacao_q2,
        BigDecimal sazonalizacao_q3,
        BigDecimal sazonalizacao_q4
) {
}


package com.synpase_energy.bff_syneng.features.contratos.acl.api.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;
import java.time.LocalDate;

/**
 * DTO de entrada do BFF para criação/registro de contrato ACL.
 *
 * IMPORTANTE: este record foi alinhado ao JSON que o frontend envia e que o
 * microsserviço Python espera (campos em snake_case).
 */
public record CreateAclContratoRequest(
        @NotNull @Positive Long unidade_id,
        @NotNull @Positive Long fornecedor_id,

        @NotNull LocalDate data_inicio,
        @NotNull LocalDate data_fim,

        @NotNull @DecimalMin("0") @Digits(integer = 12, fraction = 6) BigDecimal volume_mensal_mwh,
        @NotNull @DecimalMin("0") @Digits(integer = 12, fraction = 6) BigDecimal preco_mwh,

        @NotNull @DecimalMin("0") @DecimalMax("1") @Digits(integer = 1, fraction = 6) BigDecimal flexibilidade_min,
        @NotNull @DecimalMin("0") @DecimalMax("1") @Digits(integer = 1, fraction = 6) BigDecimal flexibilidade_max,

        @NotBlank @Size(max = 80) String fonte_energia,
        @NotBlank @Size(max = 80) String indexador_reajuste,

        @NotNull @DecimalMin("0") @DecimalMax("1") @Digits(integer = 1, fraction = 6) BigDecimal sazonalizacao_q1,
        @NotNull @DecimalMin("0") @DecimalMax("1") @Digits(integer = 1, fraction = 6) BigDecimal sazonalizacao_q2,
        @NotNull @DecimalMin("0") @DecimalMax("1") @Digits(integer = 1, fraction = 6) BigDecimal sazonalizacao_q3,
        @NotNull @DecimalMin("0") @DecimalMax("1") @Digits(integer = 1, fraction = 6) BigDecimal sazonalizacao_q4
) {
}


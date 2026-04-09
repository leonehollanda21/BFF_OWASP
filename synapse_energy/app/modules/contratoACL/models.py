from sqlalchemy import Column, Integer, String, Float, ForeignKey, CheckConstraint
from app.core.database import Base
from app.modules.contrato.models import ContratoModel


class ContratoACLModel(ContratoModel):
    """
    Contrato no Mercado Livre de Energia (ACL).
    Conforme RF1.1 - Registro de Contratos ACL com Sazonalização

    Atributos obrigatórios:
      - volumeMensalMWh (Float): Volume mensal em MWh
      - precoMWh (Float): Preço unitário em R$/MWh
      - flexibilidadeMin/Max (Float): Mínimo/Máximo em % do volume
      - fonteEnergia (String): Convencional/Incentivada/Renovável
      - indexadorReajuste (String): IPCA/IGPM
      - sazonalizacao_q1/q2/q3/q4 (Float): Percentuais por trimestre (devem somar 100%)

    Validações:
      - Volume não pode exceder limite regulatório CCEE (~500 MWh/mês)
      - Flexibilidade min <= max
      - Sazonalização must sum to 100%
    """
    __tablename__ = "contratos_acl"

    id = Column(Integer, ForeignKey("contratos.id"), primary_key=True)

    # Volume e preço (RF1.1)
    volume_mensal_mwh = Column(Float, nullable=False)  # MWh, validar <500
    preco_mwh = Column(Float, nullable=False)  # R$/MWh

    # Flexibilidade contratual (RF1.1)
    flexibilidade_min = Column(Float, nullable=False)  # % do volume
    flexibilidade_max = Column(Float, nullable=False)  # % do volume

    # Fonte de energia (RF1.1)
    fonte_energia = Column(String, nullable=False)  # Convencional/Incentivada/Renovável

    # Indexador de reajuste (RF1.1)
    indexador_reajuste = Column(String, nullable=False)  # IPCA/IGPM

    # Sazonalização (RF1.1) - percentuais por trimestre
    sazonalizacao_q1 = Column(Float, nullable=False, default=0.25)  # Q1 (Jan-Mar) em %
    sazonalizacao_q2 = Column(Float, nullable=False, default=0.25)  # Q2 (Abr-Jun) em %
    sazonalizacao_q3 = Column(Float, nullable=False, default=0.25)  # Q3 (Jul-Set) em %
    sazonalizacao_q4 = Column(Float, nullable=False, default=0.25)  # Q4 (Out-Dez) em %

    # Constraints de validação
    __table_args__ = (
        CheckConstraint('volume_mensal_mwh > 0 AND volume_mensal_mwh <= 500',
                       name='chk_volume_acl'),
        CheckConstraint('flexibilidade_min >= 0 AND flexibilidade_min <= 1',
                       name='chk_flex_min'),
        CheckConstraint('flexibilidade_max >= 0 AND flexibilidade_max <= 1',
                       name='chk_flex_max'),
        CheckConstraint('flexibilidade_min <= flexibilidade_max',
                       name='chk_flex_range'),
    )

    __mapper_args__ = {
        'polymorphic_identity': 'acl',
    }

from sqlalchemy import Column, Integer, String, Float, ForeignKey, CheckConstraint
from app.core.database import Base
from app.modules.contrato.models import ContratoModel


class ContratoCUSDModel(ContratoModel):
    """
    Contrato com distribuidora de energia (CUSD).
    Conforme RF1.2 - Registro de Contratos CUSD

    Atributos obrigatórios:
      - demandaPontaKW (Float): Demanda contratada em ponta em kW
      - demandaForaPontaKW (Float): Demanda contratada fora de ponta em kW
      - subgrupoTarifario (String): A4, A3, A2, B1-B4 (conforme ANEEL)
      - tarifaFioPonta (Float): Tarifa fio em ponta em R$/kWh
      - tarifaFioForaPonta (Float): Tarifa fio fora de ponta em R$/kWh
      - tensaoFornecimento (Float): Tensão em kV

    Validações:
      - Demanda > 0 e validar contra consumo histórico (min 95%)
      - Subgrupo deve estar em lista regulatória ANEEL
      - Tarifas fio > 0 (dados da ANEEL)
    """
    __tablename__ = "contratos_cusd"

    id = Column(Integer, ForeignKey("contratos.id"), primary_key=True)

    # Demanda contratada (RF1.2)
    demanda_ponta_kw = Column(Float, nullable=False)  # kW em ponta
    demanda_fora_ponta_kw = Column(Float, nullable=False)  # kW fora de ponta

    # Subgrupo tarifário (RF1.2) - conforme ANEEL
    subgrupo_tarifario = Column(String, nullable=False)  # Ex: A4, A3, A2, B1-B4

    # Tarifas fio (RF1.2) - uso da rede
    tarifa_fio_ponta = Column(Float, nullable=False)  # R$/kWh em ponta
    tarifa_fio_fora_ponta = Column(Float, nullable=False)  # R$/kWh fora de ponta

    # Tensão de fornecimento (RF1.2)
    tensao_fornecimento = Column(Float, nullable=False)  # em kV

    # Encargos setoriais (RF1.2) - calculados automaticamente a partir de dados ANEEL
    # Estos são informacionais; cálculo feito no service
    tarifa_cde_ponta = Column(Float, nullable=True)  # R$/kWh (CDE em ponta)
    tarifa_cde_fora_ponta = Column(Float, nullable=True)  # R$/kWh (CDE fora de ponta)
    tarifa_ess = Column(Float, nullable=True)  # R$/kWh (ESS - Encargo de Serviços do Sistema)

    # Constraints de validação
    __table_args__ = (
        CheckConstraint('demanda_ponta_kw > 0', name='chk_demanda_ponta_cusd'),
        CheckConstraint('demanda_fora_ponta_kw > 0', name='chk_demanda_fora_ponta_cusd'),
        CheckConstraint('tarifa_fio_ponta > 0', name='chk_tarifa_ponta_cusd'),
        CheckConstraint('tarifa_fio_fora_ponta > 0', name='chk_tarifa_fora_ponta_cusd'),
        CheckConstraint('tensao_fornecimento > 0', name='chk_tensao_cusd'),
    )

    __mapper_args__ = {
        'polymorphic_identity': 'cusd',
    }
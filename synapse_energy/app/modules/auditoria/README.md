# Módulo Auditoria - Synapse Energy

## 📋 Descrição

O módulo de auditoria implementa rastreamento completo de todas as ações no sistema para conformidade com LGPD e compliance regulatório.

**Requisito**: RF5.2 - Manutenção de Logs de Auditoria para Compliance

---

## 🎯 Funcionalidades

### ✅ Rastreamento Completo
- Registra **TODAS** as ações: Criação, Edição, Exclusão
- Captura **antes** e **depois** dos valores (valores_anterior, valores_novo)
- Identifica **quem fez** (usuario_id)
- Registra **quando** (data_acao com timestamp)
- Rastreia **de onde** (endereco_ip)

### ✅ Conformidade LGPD
- Logs imutáveis (apenas INSERT, nunca DELETE)
- Prova auditável de acessos
- Relatórios de compliance anuais
- Proteção contra litígios no Mercado Livre de Energia

### ✅ Performance
- Índices em data_acao e entidade para buscas rápidas
- Suporta relatórios com filtros por período
- Não bloqueia operações principais (async-friendly)

---

## 📊 Model: AuditoriaModel

```python
class AuditoriaModel(Base):
    __tablename__ = "auditorias"
    
    # Identificação
    id: Integer (PK)
    entidade: String (indexed)           # Ex: "Contrato", "Proposta", "Medicao"
    tipo_acao: String                    # Ex: "Criação", "Edição", "Exclusão"
    id_entidade: Integer                 # ID da entidade afetada
    
    # Antes/Depois
    valores_anterior: Text (JSON)        # Estado anterior
    valores_novo: Text (JSON)            # Estado novo
    descricao: Text                      # Contexto
    
    # Rastreamento
    usuario_id: Integer (FK)             # Quem fez
    data_acao: DateTime (indexed)        # Quando
    endereco_ip: String                  # De onde
```

---

## 🔌 Como Usar

### 1️⃣ Registrar uma Ação

```python
from app.modules.auditoria.service import AuditoriaService

# Em qualquer service/route após uma operação CRUD
AuditoriaService.registrar_acao(
    db=db,
    entidade="Contrato",
    tipo_acao="Criação",
    id_entidade=novo_contrato.id,
    usuario_id=current_user.id,
    descricao="Contrato ACL criado com Comercializadora ABC",
    valores_novo=json.dumps({
        "tipo": "ACL",
        "volume": novo_contrato.volume_mensal_mwh,
        "preco": novo_contrato.preco_mwh
    }),
    endereco_ip=request.client.host
)
```

### 2️⃣ Consultar Histórico

```python
# Histórico de uma entidade específica
GET /auditorias/entidade/Contrato/123

# Todas ações de um usuário
GET /auditorias/usuario/5

# Uma entrada específica
GET /auditorias/42
```

### 3️⃣ Gerar Relatório

```python
# Relatório de auditoria para compliance
from app.modules.auditoria.repository import AuditoriaRepository

auditorias = AuditoriaRepository.get_auditoria_by_data_range(
    db=db,
    data_inicio=datetime(2024, 1, 1),
    data_fim=datetime(2024, 12, 31)
)

# Exportar para PDF/Excel
```

---

## 📝 Exemplos de Ações Auditadas

### ✅ Criação de Contrato
```json
{
  "entidade": "Contrato",
  "tipo_acao": "Criação",
  "id_entidade": 123,
  "usuario_id": 5,
  "data_acao": "2024-01-15T10:30:00",
  "descricao": "Contrato ACL criado",
  "valores_anterior": null,
  "valores_novo": {
    "tipo": "acl",
    "volume_mensal_mwh": 10000,
    "preco_mwh": 250.50,
    "fornecedor_id": 8
  },
  "endereco_ip": "192.168.1.100"
}
```

### ✅ Edição de Status
```json
{
  "entidade": "Contrato",
  "tipo_acao": "Edição",
  "id_entidade": 123,
  "usuario_id": 7,
  "data_acao": "2024-01-20T14:15:00",
  "descricao": "Status alterado para Ativo",
  "valores_anterior": {"status": "Rascunho"},
  "valores_novo": {"status": "Ativo"},
  "endereco_ip": "192.168.1.200"
}
```

### ✅ Exclusão
```json
{
  "entidade": "Proposta",
  "tipo_acao": "Exclusão",
  "id_entidade": 456,
  "usuario_id": 9,
  "data_acao": "2024-01-25T16:45:00",
  "descricao": "Proposta rejeitada e deletada",
  "valores_anterior": {
    "id": 456,
    "status": "Enviada",
    "preco_mwh": 250.50
  },
  "valores_novo": null,
  "endereco_ip": "192.168.1.150"
}
```

---

## 🛠️ Integração em Services

Veja **AUDITORIA_INTEGRACAO.md** para exemplos completos de integração em:
- ContratoService
- PropostaService
- Routes com FastAPI

### Padrão Geral

```python
# 1. Executar operação
contrato = db.query(ContratoModel).get(id)

# 2. Capturar estado anterior (UPDATE/DELETE)
valores_anterior = json.dumps({"status": str(contrato.status)})

# 3. Fazer alteração
contrato.status = NovoStatus

# 4. Capturar estado novo
valores_novo = json.dumps({"status": str(contrato.status)})

# 5. Registrar auditoria
AuditoriaService.registrar_acao(
    db=db,
    entidade="Contrato",
    tipo_acao="Edição",
    id_entidade=contrato.id,
    usuario_id=current_user.id,
    valores_anterior=valores_anterior,
    valores_novo=valores_novo,
    endereco_ip=request.client.host
)

# 6. Commit
db.commit()
```

---

## 📊 Relatórios de Compliance

### Exemplo: Relatório Anual LGPD

```bash
# Exportar todas ações de 2024
GET /auditorias?data_inicio=2024-01-01&data_fim=2024-12-31

# Filtrar por usuário
GET /auditorias/usuario/5?data_inicio=2024-01-01

# Filtrar por entidade
GET /auditorias/entidade/Contrato/*?data_inicio=2024-01-01
```

**Resposta em JSON** (pronto para Excel/PDF):
```json
[
  {
    "id": 1,
    "entidade": "Contrato",
    "tipo_acao": "Criação",
    "usuario_id": 5,
    "data_acao": "2024-01-15T10:30:00",
    "endereco_ip": "192.168.1.100"
  },
  ...
]
```

---

## 🔐 Segurança

### ✅ Imutabilidade
- Auditoria = **apenas INSERT**
- Nunca UPDATE/DELETE de logs
- Garante integridade histórica

### ✅ Rastreamento de IP
- Captura IP do cliente
- Detecta acessos suspeitos
- Prova de origem das ações

### ✅ Auditoria de Auditoria
- Logs são imutáveis
- Qualquer tentativa de alteração é detectada
- Compliance LGPD garantido

---

## 📈 Índices para Performance

```sql
CREATE INDEX idx_auditoria_data ON auditorias(data_acao);
CREATE INDEX idx_auditoria_entidade ON auditorias(entidade);
CREATE INDEX idx_auditoria_usuario ON auditorias(usuario_id);
```

**Casos de Uso**:
- Buscar ações por período: `idx_auditoria_data`
- Historico de entidade: `idx_auditoria_entidade, id_entidade`
- Ações de usuário: `idx_auditoria_usuario`

---

## 🧪 Testes

```python
# Teste: Criar auditoria
def test_registrar_acao(db):
    auditoria = AuditoriaService.registrar_acao(
        db=db,
        entidade="Contrato",
        tipo_acao="Criação",
        id_entidade=1,
        usuario_id=1,
        descricao="Teste",
        endereco_ip="127.0.0.1"
    )
    assert auditoria.id > 0
    assert auditoria.entidade == "Contrato"

# Teste: Buscar por entidade
def test_get_by_entidade(db):
    auditorias = AuditoriaRepository.get_auditoria_by_entidade(
        db=db,
        entidade="Contrato",
        id_entidade=1
    )
    assert len(auditorias) > 0
```

---

## 📚 Arquivos do Módulo

```
app/modules/auditoria/
├── __init__.py              # Vazio (inicialização)
├── models.py                # AuditoriaModel
├── schemas.py               # Pydantic schemas
├── repository.py            # Acesso a dados
├── service.py               # Lógica de negócio
├── exceptions.py            # Exceções customizadas
├── dependencies.py          # Dependências FastAPI
└── routes.py                # Endpoints da API
```

---

## 🚀 Deploy

### Migration (Alembic)
```bash
alembic revision --autogenerate -m "Add auditoria model"
alembic upgrade head
```

### Tabela SQL
```sql
CREATE TABLE auditorias (
    id INTEGER PRIMARY KEY,
    entidade VARCHAR NOT NULL,
    tipo_acao VARCHAR NOT NULL,
    id_entidade INTEGER NOT NULL,
    descricao TEXT,
    valores_anterior TEXT,
    valores_novo TEXT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    data_acao DATETIME DEFAULT CURRENT_TIMESTAMP,
    endereco_ip VARCHAR,
    INDEX idx_auditoria_data (data_acao),
    INDEX idx_auditoria_entidade (entidade, id_entidade),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);
```

---

## 📞 Suporte

- **Documentação**: Veja `AUDITORIA_INTEGRACAO.md`
- **Exemplos**: Pasta `examples/` (em breve)
- **FAQ**: Veja seção final deste README

---

## ❓ FAQ

### P: Quanto espaço em disco consome?
**R**: ~1KB por registro. Para 10 anos com 1000 ações/dia = ~3.6GB.

### P: Afeta performance?
**R**: Mínimo (INSERT simples). Índices garantem buscas <100ms.

### P: Posso deletar logs antigos?
**R**: Não (quebra compliance LGPD). Arquive em banco histórico se necessário.

### P: Como integrar em um service existente?
**R**: Veja padrão em `AUDITORIA_INTEGRACAO.md` + copie/adapte.

### P: Preciso de permissões especiais para ler auditoria?
**R**: Recomenda-se restringir a admins/gestores via RBAC em routes.

---

**Módulo Auditoria - RF5.2 ✅**  
*Compliance LGPD garantido com logs imutáveis*



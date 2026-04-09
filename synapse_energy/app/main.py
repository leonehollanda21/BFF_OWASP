from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import uuid

from app.core.database import engine, Base


import app.modules


from app.modules.fornecedor.routes import router as fornecedor_router
from app.modules.contrato.routes import router as contrato_router
from app.modules.unidadeConsumidora.routes import router as unidade_router
from app.modules.medicao.routes import router as medicao_router
from app.modules.usuario.routes import router as usuario_router
from app.modules.empresa.routes import router as empresa_router
from app.modules.simulacao.routes import router as simulacao_router

# RF1.* Routes (Contratos)
from app.modules.contratoACL.routes import router as acl_router
from app.modules.contradorCUSD.routes import router as cusd_router
from app.modules.documento.routes import router as documento_router
from app.modules.alerta.routes import router as alerta_router
from app.modules.auditoria.routes import router as auditoria_router

# Import Models para criar tabelas
import app.modules.fornecedor.models
import app.modules.unidadeConsumidora.models
import app.modules.contrato.models
import app.modules.medicao.models
import app.modules.usuario.models
import app.modules.auditoria.models
# Agora que a Base conhece os modelos, o create_all vai funcionar
Base.metadata.create_all(bind=engine)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)

logger = logging.getLogger("synapse")


class RequestIdLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        # Log mínimo (sem vazar Authorization)
        logger.info(
            "REQ %s %s request_id=%s client=%s ua=%s",
            request.method,
            request.url.path,
            request_id,
            request.client.host if request.client else None,
            request.headers.get("user-agent"),
        )

        try:
            response = await call_next(request)
        except Exception as exc:
            # Se cair aqui, foi erro dentro do FastAPI (não "invalid http request")
            logger.exception("Unhandled error request_id=%s path=%s", request_id, request.url.path)
            return JSONResponse(
                status_code=500,
                content={
                    "detail": "Erro interno no servidor",
                    "request_id": request_id,
                    "path": request.url.path,
                },
            )

        response.headers["X-Request-ID"] = request_id
        return response


app = FastAPI(
    title="Synapse Energia API",
    description="Sistema de Gestão para Consumidores do Grupo A no Mercado Livre",
    version="1.0.0",
    swagger_ui_parameters={
        "deepLinking": True,
        "displayOperationId": True,
        "docExpansion": "list",
        "defaultModelsExpandDepth": 1,
        "defaultModelExpandDepth": 1,
    },
)

# Middleware de request-id/logging (debug BFF)
app.add_middleware(RequestIdLoggingMiddleware)

# ============================================================================
# CORS Configuration (RF1.* - Segurança)
# ============================================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",      # Lovable/Frontend local
        "http://localhost:5174",      # Lovable frontend alternative port
        "http://localhost:3000",      # React dev default
        "http://localhost:8000",      # Backend local
        "http://localhost:8080",      # Vue dev default
        "https://api.synapse-energy.com",  # Production
        "http://192.168.2.27:8080",   # Local network
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Rate-Limit-Remaining"],
)

# ============================================================================
# REGISTRO DAS ROTAS
# ============================================================================

# Base Routes
app.include_router(usuario_router)
app.include_router(empresa_router)
app.include_router(unidade_router)

# RF1.* Routes (Contratos - Negociação)
app.include_router(fornecedor_router)
app.include_router(contrato_router)
app.include_router(acl_router)
app.include_router(cusd_router)
app.include_router(documento_router)
app.include_router(alerta_router)

# RF2.* Routes (Monitoramento e Consumo)
app.include_router(medicao_router)

# RF3.* Routes (Simulação e Análise)
app.include_router(simulacao_router)

# RF5.* Routes (Auditoria e Conformidade)
app.include_router(auditoria_router)

@app.get("/")
def read_root():
    return {"message": "Tabelas criadas com sucesso e API Synapse rodando! 🚀"}
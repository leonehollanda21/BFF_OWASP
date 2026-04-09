"""
Routes para Documentos - RF1.3
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import SessionLocal
from app.modules.documento.models import DocumentoModel
from app.modules.documento.service import DocumentoService
from app.modules.documento.schemas import DocumentoResponse
from app.core.security import get_current_user


router = APIRouter(prefix="/api/documentos", tags=["documentos"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/{contrato_id}/upload", status_code=status.HTTP_201_CREATED)
async def upload_documento(
    contrato_id: int,
    arquivo: UploadFile = File(...),
    tipo_documento: str = "Contrato PDF",
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Upload de documento"""
    try:
        conteudo = await arquivo.read()
        doc, caminho = DocumentoService.upload_documento(
            db=db,
            contrato_id=contrato_id,
            nome_arquivo=arquivo.filename,
            conteudo_arquivo=conteudo,
            tipo_documento=tipo_documento,
            usuario_id=current_user.id
        )
        return {"id": doc.id, "nome": doc.nome_arquivo, "caminho": doc.caminho_url}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/contrato/{contrato_id}", response_model=List[DocumentoResponse])
def listar_documentos_contrato(contrato_id: int, db: Session = Depends(get_db)):
    """Lista documentos de um contrato"""
    return DocumentoService.listar_documentos_contrato(db, contrato_id)


@router.get("/{documento_id}", response_model=DocumentoResponse)
def obter_documento(documento_id: int, db: Session = Depends(get_db)):
    """Obtém documento"""
    documento = db.query(DocumentoModel).filter(DocumentoModel.id == documento_id).first()
    if not documento:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    return documento


@router.delete("/{documento_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_documento(documento_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Deleta documento"""
    try:
        DocumentoService.deletar_documento(db=db, documento_id=documento_id, usuario_id=current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/validar/arquivo")
async def validar_arquivo(arquivo: UploadFile = File(...)):
    """Valida arquivo"""
    conteudo = await arquivo.read()
    valido, msg = DocumentoService.validar_arquivo(arquivo.filename, len(conteudo))
    return {"valido": valido, "mensagem": msg, "extensoes_permitidas": list(DocumentoService.EXTENSOES_PERMITIDAS)}


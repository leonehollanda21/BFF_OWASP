class AuditoriaException(Exception):
    """Exceção base para auditoria."""
    pass


class AuditoriaNotFound(AuditoriaException):
    """Auditoria não encontrada."""
    pass


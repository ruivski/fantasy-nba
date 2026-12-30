"""Erros de acesso e de leitura dos dados da ESPN."""


class ErroESPN(Exception):
    """Não foi possível obter dados de confiança da ESPN."""


class ErroAcesso(ErroESPN):
    """A ESPN recusou o acesso à liga."""


class ErroLigacao(ErroESPN):
    """A ESPN não respondeu."""


class ErroResposta(ErroESPN):
    """A ESPN respondeu de uma forma que não esperávamos."""


class SemAdversario(ErroResposta):
    """Esta semana não há adversário. É normal nos playoffs."""

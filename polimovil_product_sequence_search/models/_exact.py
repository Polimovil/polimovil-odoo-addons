POSITIVE_OPERATORS = ('ilike', '=ilike', 'like', '=like', '=')


def escape_like(value):
    """Escapa comodines de LIKE para que =ilike sea una comparación exacta
    (sin distinguir mayúsculas)."""
    return value.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def merge_exact_first(exact, results, limit):
    """exact: recordset con coincidencias exactas; results: [(id, name)].
    Devuelve las exactas primero y luego el resto, sin duplicados."""
    exact_pairs = [(rec.id, rec.display_name) for rec in exact.sudo()]
    exact_ids = {rid for rid, _name in exact_pairs}
    merged = exact_pairs + [pair for pair in results if pair[0] not in exact_ids]
    return merged[:limit] if limit else merged

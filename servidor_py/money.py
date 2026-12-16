"""Convierte importes a centavos para calcular cobros y premios con enteros."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# Con este límite, el campo REAL de SQLite conserva los centavos de cada saldo.
LIMITE_CENTAVOS = 10**15


def cents(value, *, stored: bool = False) -> int:
    try:
        monto = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Monto inválido") from exc
    if not monto.is_finite() or monto.copy_abs() >= LIMITE_CENTAVOS // 100:
        raise ValueError("Monto fuera de rango")
    # Solo se redondean saldos guardados que puedan arrastrar decimales residuales.
    redondeado = monto.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if not stored and monto != redondeado:
        raise ValueError("Usa como máximo dos decimales")
    return int(redondeado * 100)

"""Экспорт конфигурации с учётом зон по приближению."""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, MutableMapping, Set


HallId = int
AnchorMapping = Mapping[str, Any]
ZoneMapping = Mapping[str, Any]


def _extract_halls(payload: Mapping[str, Any], single_key: str, plural_key: str) -> Set[HallId]:
    """Возвращает набор идентификаторов залов из словаря.

    Поддерживаются варианты с одиночным ключом (``hall_id``/``anchor_hall``)
    и со списком (``hall_ids``/``anchor_halls``). Пустые значения
    интерпретируются как отсутствие привязки.
    """

    if plural_key in payload and payload[plural_key] is not None:
        value = payload[plural_key]
        if isinstance(value, (list, tuple, set)):
            return {int(item) for item in value}
    if single_key in payload and payload[single_key] is not None:
        return {int(payload[single_key])}
    return set()


def export_anchors_with_zones(
    anchors: Iterable[AnchorMapping], proximity_zones: Iterable[ZoneMapping]
) -> Dict[HallId, List[Dict[str, Any]]]:
    """Формирует экспорт якорей с отметкой ``anch_zone``.

    Для каждого зала возвращается список словарей-якорей. Если к якорю
    прикреплена зона по приближению, он получает флаг ``anch_zone`` в тех
    залах, к которым относится соответствующая зона. Пример элемента экспорта:
    ``{"id": 100, "x": 0, "y": 0, "z": 10, "anch_zone": True}``.
    """

    zones_by_anchor: Dict[int, Set[HallId]] = {}
    for zone in proximity_zones:
        anchor_id = int(zone["anchor_id"])
        halls = _extract_halls(zone, "hall_id", "hall_ids")
        if not halls:
            continue
        zones_by_anchor.setdefault(anchor_id, set()).update(halls)

    result: Dict[HallId, List[Dict[str, Any]]] = {}
    for anchor in anchors:
        anchor_id = int(anchor["id"])
        anchor_halls = _extract_halls(anchor, "hall_id", "hall_ids")
        if not anchor_halls:
            anchor_halls = zones_by_anchor.get(anchor_id, set())

        common_fields: MutableMapping[str, Any] = {
            key: value
            for key, value in anchor.items()
            if key not in {"hall_id", "hall_ids"}
        }

        for hall_id in anchor_halls:
            anchor_export = dict(common_fields)
            if hall_id in zones_by_anchor.get(anchor_id, set()):
                anchor_export["anch_zone"] = True
            result.setdefault(hall_id, []).append(anchor_export)

    return result


__all__ = ["export_anchors_with_zones"]

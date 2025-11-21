from rg_interp.config_export import export_anchors_with_zones


def test_anchor_flagged_when_zone_attached() -> None:
    anchors = [
        {"id": 100, "x": 0, "y": 0, "z": 10, "hall_id": 1},
    ]
    proximity_zones = [
        {"id": 1, "anchor_id": 100, "hall_id": 1},
    ]

    exported = export_anchors_with_zones(anchors, proximity_zones)

    assert exported[1] == [
        {"id": 100, "x": 0, "y": 0, "z": 10, "anch_zone": True}
    ]


def test_anchor_flag_applied_only_for_related_halls() -> None:
    anchors = [
        {"id": 200, "x": 1, "y": 2, "z": 3, "hall_ids": [1, 2]},
    ]
    proximity_zones = [
        {"id": 2, "anchor_id": 200, "hall_id": 2},
    ]

    exported = export_anchors_with_zones(anchors, proximity_zones)

    assert exported[1] == [{"id": 200, "x": 1, "y": 2, "z": 3}]
    assert exported[2] == [
        {"id": 200, "x": 1, "y": 2, "z": 3, "anch_zone": True}
    ]


def test_anchor_inherits_hall_from_zone_when_missing() -> None:
    anchors = [
        {"id": 300, "x": -1, "y": -2, "z": -3},
    ]
    proximity_zones = [
        {"id": 3, "anchor_id": 300, "hall_ids": [5]},
    ]

    exported = export_anchors_with_zones(anchors, proximity_zones)

    assert exported[5] == [
        {"id": 300, "x": -1, "y": -2, "z": -3, "anch_zone": True}
    ]

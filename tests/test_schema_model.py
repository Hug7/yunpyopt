"""Tests for yunpyopt.domain.schema_model."""

from __future__ import annotations

import pytest

from yunpyopt.domain.schema import (
    CargoOrder,
    CargoSubOrder,
    CargoSubOrderLabelValue,
    Carrier,
    CarrierLabelValue,
    Dimension,
    DistMatrixCode,
    Label,
    LabelApply,
    LabelApplyItem,
    LabelValue,
    Location,
    LocationLabelValue,
    Vehicle,
    VehicleModel,
    VehicleModelDimensionValue,
    VehicleModelLabelValue,
)
from yunpyopt.domain.schema_model import SchemaModel


def _schema_with_label(*apply_items: str) -> SchemaModel:
    schema = SchemaModel()
    schema.add_label(Label(code="ZONE"))
    for value in ("A", "B"):
        schema.add_label_value(LabelValue(label_code="ZONE", label_value=value))
    for item in apply_items:
        schema.add_label_apply(LabelApply(label_code="ZONE", apply_item=item))
    return schema


def _add_location(schema: SchemaModel, code: str = "L1") -> None:
    schema.add_location(Location(code=code, lng=121.5, lat=31.2))


def _add_vehicle_model(schema: SchemaModel) -> None:
    schema.add_dist_matrix_code(DistMatrixCode(code="D1"))
    schema.add_vehicle_model(VehicleModel(code="VM1", dist_matrix_code="D1"))


def _schema_with_order() -> SchemaModel:
    schema = _schema_with_label(LabelApplyItem.ORDER)
    _add_location(schema, "L1")
    _add_location(schema, "L2")
    schema.add_cargo_order(
        CargoOrder(
            code="O1",
            pick_location_code="L1",
            drop_location_code="L2",
            earliest_pick_datetime="2026-01-01 08:00:00",
            latest_pick_datetime="2026-01-01 18:00:00",
            earliest_drop_datetime="2026-01-01 08:00:00",
            latest_drop_datetime="2026-01-02 18:00:00",
        )
    )
    schema.add_cargo_sub_order(CargoSubOrder(cargo_order_code="O1", cargo_sub_order_code="S1", quantity=1))
    return schema


class TestLocationLabelValueValidation:
    def test_valid_value_is_added(self) -> None:
        schema = _schema_with_label(LabelApplyItem.LOCATION)
        _add_location(schema)

        schema.add_location_label_value(LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"))

        assert len(schema.location_manager.location_label_values) == 1

    @pytest.mark.parametrize(
        ("label_code", "label_value", "message"),
        [
            ("UNKNOWN", "A", "Label UNKNOWN not exists"),
            ("ZONE", "UNKNOWN", "not exists"),
        ],
    )
    def test_unknown_label_or_value_is_rejected(self, label_code: str, label_value: str, message: str) -> None:
        schema = _schema_with_label(LabelApplyItem.LOCATION)
        _add_location(schema)

        with pytest.raises(ValueError, match=message):
            schema.add_location_label_value(
                LocationLabelValue(location_code="L1", label_code=label_code, label_value=label_value)
            )

    def test_requires_label_apply_location(self) -> None:
        schema = _schema_with_label(LabelApplyItem.CARRIER)
        _add_location(schema)

        with pytest.raises(ValueError, match="not support"):
            schema.add_location_label_value(LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"))

    def test_duplicate_value_is_rejected(self) -> None:
        schema = _schema_with_label(LabelApplyItem.LOCATION)
        _add_location(schema)
        schema.add_location_label_value(LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"))

        with pytest.raises(ValueError, match="repeated"):
            schema.add_location_label_value(LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"))

    def test_different_values_for_same_label_are_allowed(self) -> None:
        schema = _schema_with_label(LabelApplyItem.LOCATION)
        _add_location(schema)
        schema.add_location_label_value(LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"))

        schema.add_location_label_value(LocationLabelValue(location_code="L1", label_code="ZONE", label_value="B"))

        assert len(schema.location_manager.location_label_values) == 2


class TestVehicleLocationValidation:
    @staticmethod
    def _schema() -> SchemaModel:
        schema = SchemaModel()
        _add_vehicle_model(schema)
        _add_location(schema, "L1")
        _add_location(schema, "L2")
        schema.add_carrier(Carrier(code="C1"))
        return schema

    def test_existing_origin_and_destination_are_accepted(self) -> None:
        schema = self._schema()

        schema.add_vehicle(
            Vehicle(
                carrier_code="C1",
                vehicle_model_code="VM1",
                count=1,
                origin_location_code="L1",
                destination_location_code="L2",
            )
        )

        assert len(schema.carrier_manager.vehicles) == 1

    @pytest.mark.parametrize(
        ("field", "message"),
        [
            ("origin_location_code", "Origin location code UNKNOWN not exists"),
            ("destination_location_code", "Destination location code UNKNOWN not exists"),
        ],
    )
    def test_unknown_origin_or_destination_is_rejected(self, field: str, message: str) -> None:
        schema = self._schema()
        vehicle = Vehicle(
            carrier_code="C1",
            vehicle_model_code="VM1",
            count=1,
            **{field: "UNKNOWN"},
        )

        with pytest.raises(ValueError, match=message):
            schema.add_vehicle(vehicle)


class TestCarrierLabelValueValidation:
    def test_valid_carrier_label_value_is_added(self) -> None:
        schema = _schema_with_label(LabelApplyItem.CARRIER)
        schema.add_carrier(Carrier(code="C1"))

        schema.add_carrier_label_value(CarrierLabelValue(carrier_code="C1", label_code="ZONE", label_value="A"))

        assert len(schema.carrier_manager.carrier_label_values) == 1

    def test_unknown_carrier_is_rejected(self) -> None:
        schema = _schema_with_label(LabelApplyItem.CARRIER)

        with pytest.raises(ValueError, match="Carrier code C1 not exists"):
            schema.add_carrier_label_value(CarrierLabelValue(carrier_code="C1", label_code="ZONE", label_value="A"))


class TestCargoSubOrderLabelValueValidation:
    def test_existing_sub_order_is_accepted(self) -> None:
        schema = _schema_with_order()

        schema.add_cargo_sub_order_label_value(
            CargoSubOrderLabelValue(
                cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="A"
            )
        )

        assert len(schema.cargo_order_manager.cargo_sub_order_label_values) == 1

    def test_unknown_sub_order_is_rejected(self) -> None:
        schema = _schema_with_order()

        with pytest.raises(ValueError, match="not exists"):
            schema.add_cargo_sub_order_label_value(
                CargoSubOrderLabelValue(
                    cargo_order_code="O1", cargo_sub_order_code="S2", label_code="ZONE", label_value="A"
                )
            )

    def test_duplicate_value_is_rejected(self) -> None:
        schema = _schema_with_order()
        schema.add_cargo_sub_order_label_value(
            CargoSubOrderLabelValue(
                cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="A"
            )
        )

        with pytest.raises(ValueError, match="already exists"):
            schema.add_cargo_sub_order_label_value(
                CargoSubOrderLabelValue(
                    cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="A"
                )
            )

    def test_different_values_for_same_label_are_allowed(self) -> None:
        schema = _schema_with_order()
        schema.add_cargo_sub_order_label_value(
            CargoSubOrderLabelValue(
                cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="A"
            )
        )

        schema.add_cargo_sub_order_label_value(
            CargoSubOrderLabelValue(
                cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="B"
            )
        )

        assert len(schema.cargo_order_manager.cargo_sub_order_label_values) == 2


class TestVehicleModelReferenceValidation:
    def test_dimension_value_requires_existing_vehicle_model(self) -> None:
        schema = SchemaModel()
        schema.add_dimension(Dimension(code="WEIGHT", precision=0))

        with pytest.raises(ValueError, match="Vehicle model code VM1 not exists"):
            schema.add_vehicle_model_dimension_value(
                VehicleModelDimensionValue(vehicle_model_code="VM1", dimension_code="WEIGHT", dimension_value=1)
            )

    def test_valid_dimension_value_is_added(self) -> None:
        schema = SchemaModel()
        _add_vehicle_model(schema)
        schema.add_dimension(Dimension(code="WEIGHT", precision=0))

        schema.add_vehicle_model_dimension_value(
            VehicleModelDimensionValue(vehicle_model_code="VM1", dimension_code="WEIGHT", dimension_value=1)
        )

        assert len(schema.vehicle_model_manager.vehicle_model_dimension_values) == 1

    def test_label_value_requires_existing_vehicle_model(self) -> None:
        schema = _schema_with_label(LabelApplyItem.VEHICLE_MODEL)

        with pytest.raises(ValueError, match="Vehicle model code VM1 not exists"):
            schema.add_vehicle_model_label_value(
                VehicleModelLabelValue(vehicle_model_code="VM1", label_code="ZONE", label_value="A")
            )

    def test_label_value_requires_vehicle_model_label_apply(self) -> None:
        schema = _schema_with_label(LabelApplyItem.LOCATION)
        _add_vehicle_model(schema)

        with pytest.raises(ValueError, match="not support"):
            schema.add_vehicle_model_label_value(
                VehicleModelLabelValue(vehicle_model_code="VM1", label_code="ZONE", label_value="A")
            )

    def test_valid_label_value_is_added(self) -> None:
        schema = _schema_with_label(LabelApplyItem.VEHICLE_MODEL)
        _add_vehicle_model(schema)

        schema.add_vehicle_model_label_value(
            VehicleModelLabelValue(vehicle_model_code="VM1", label_code="ZONE", label_value="A")
        )

        assert len(schema.vehicle_model_manager.vehicle_model_label_values) == 1


class TestPrimaryKeyEquality:
    @pytest.mark.parametrize(
        ("left", "right"),
        [
            (
                LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"),
                LocationLabelValue(location_code="L1", label_code="ZONE", label_value="B"),
            ),
            (
                CarrierLabelValue(carrier_code="C1", label_code="ZONE", label_value="A"),
                CarrierLabelValue(carrier_code="C1", label_code="ZONE", label_value="B"),
            ),
            (
                CargoSubOrderLabelValue(
                    cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="A"
                ),
                CargoSubOrderLabelValue(
                    cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="B"
                ),
            ),
            (
                VehicleModelLabelValue(vehicle_model_code="VM1", label_code="ZONE", label_value="A"),
                VehicleModelLabelValue(vehicle_model_code="VM1", label_code="ZONE", label_value="B"),
            ),
        ],
    )
    def test_label_values_include_label_value_in_primary_key(self, left: object, right: object) -> None:
        assert left != right

    @pytest.mark.parametrize(
        ("left", "right"),
        [
            (
                LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"),
                LocationLabelValue(location_code="L1", label_code="ZONE", label_value="A"),
            ),
            (
                CarrierLabelValue(carrier_code="C1", label_code="ZONE", label_value="A"),
                CarrierLabelValue(carrier_code="C1", label_code="ZONE", label_value="A"),
            ),
            (
                CargoSubOrderLabelValue(
                    cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="A"
                ),
                CargoSubOrderLabelValue(
                    cargo_order_code="O1", cargo_sub_order_code="S1", label_code="ZONE", label_value="A"
                ),
            ),
            (
                VehicleModelLabelValue(vehicle_model_code="VM1", label_code="ZONE", label_value="A"),
                VehicleModelLabelValue(vehicle_model_code="VM1", label_code="ZONE", label_value="A"),
            ),
        ],
    )
    def test_identical_label_values_compare_equal(self, left: object, right: object) -> None:
        assert left == right
        assert hash(left) == hash(right)

    def test_vehicle_compares_by_primary_key(self) -> None:
        left = Vehicle(
            carrier_code="C1",
            vehicle_model_code="VM1",
            count=1,
            origin_location_code="L1",
            destination_location_code="L2",
        )
        right = Vehicle(carrier_code="C1", vehicle_model_code="VM1", count=2)

        assert left == right
        assert hash(left) == hash(right)

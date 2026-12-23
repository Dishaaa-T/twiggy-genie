from app.schemas import DishDataset, RestaurantDataset
from app.services.dataset_importer import dish_to_record, restaurant_to_record


def test_restaurant_dataset_mapping():
    record = RestaurantDataset.model_validate(
        {
            "id": "R001",
            "name": "Test Restaurant",
            "city": "Pune",
            "cuisine": "South Indian",
            "description": "Test description",
            "lat": 18.52,
            "lng": 73.85,
            "rating": 4.5,
            "open_hours": "10:00-23:00",
            "is_open": True,
            "price_band": 2,
        }
    )

    assert restaurant_to_record(record) == {
        "id": "R001",
        "name": "Test Restaurant",
        "city": "Pune",
        "cuisine": ["South Indian"],
        "description": "Test description",
        "latitude": 18.52,
        "longitude": 73.85,
        "rating": record.rating,
        "open_hours": "10:00-23:00",
        "is_open": True,
        "price_band": "2",
    }


def test_dish_dataset_mapping_preserves_egg_category():
    record = DishDataset.model_validate(
        {
            "id": "D0001",
            "restaurant_id": "R001",
            "name": "Egg Dish",
            "veg_type": "egg",
            "jain_friendly": False,
            "spice_level": 3,
            "allergens": ["egg"],
            "price": 250,
            "prep_minutes": 15,
            "rating": 4.2,
        }
    )

    mapped = dish_to_record(record)

    assert mapped["is_veg"] is False
    assert mapped["category"] == "egg"
    assert mapped["spice_level"] == "medium"
    assert mapped["prep_time_minutes"] == 15


def test_dish_dataset_mapping_handles_zero_spice_level():
    record = DishDataset.model_validate(
        {
            "id": "D0013",
            "restaurant_id": "R001",
            "name": "Mild Dish",
            "veg_type": "veg",
            "jain_friendly": False,
            "spice_level": 0,
            "allergens": [],
            "price": 200,
            "prep_minutes": 10,
            "rating": 4.0,
        }
    )

    assert dish_to_record(record)["spice_level"] == "mild"

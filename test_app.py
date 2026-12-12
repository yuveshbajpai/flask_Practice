
import pytest
from app import app, mongo
from bson.objectid import ObjectId


@pytest.fixture
def client():
    app.config["TESTING"] = True

    # Use a separate test database
    with app.app_context():
        mongo.db.students.delete_many({})

        student_id = ObjectId("66fddff25f4b5f6a0a123456")

        mongo.db.students.insert_one({
            "_id": student_id,
            "name": "Test Student",
            "email": "test@student.com",
            "course": "Flask"
        })

    yield app.test_client()

    # Clean up test data
    with app.app_context():
        mongo.db.students.delete_many({})


def test_home_page(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b"Test Student" in response.data


def test_health(client):
    response = client.get('/health')
    assert response.status_code == 200

    data = response.get_json()
    assert data["status"] == "UP"
    assert data["mongodb"] == "Connected"


def test_add_student(client):
    data = {
        "name": "New User",
        "email": "new@user.com",
        "course": "Python"
    }

    response = client.post('/add', data=data, follow_redirects=True)

    assert response.status_code == 200
    assert b"New User" in response.data


def test_update_student(client):
    student_id = "66fddff25f4b5f6a0a123456"

    data = {
        "name": "Updated Name",
        "email": "updated@student.com",
        "course": "Updated Course"
    }

    response = client.post(
        f'/update/{student_id}',
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Updated Name" in response.data


def test_delete_student(client):
    with app.app_context():
        student_id = mongo.db.students.insert_one({
            "name": "Temp User",
            "email": "temp@user.com",
            "course": "Temp Course"
        }).inserted_id

    response = client.get(
        f'/delete/{student_id}',
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Temp User" not in response.data

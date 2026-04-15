import pytest
from pydantic import ValidationError
from app.schemas.user import UserUpdate, UserBase

def test_user_update_validation_first_name_empty():
    with pytest.raises(ValidationError) as excinfo:
        UserUpdate(firstName="")
    assert "firstName cannot be empty" in str(excinfo.value)

def test_user_update_validation_experience_level_invalid():
    with pytest.raises(ValidationError) as excinfo:
        UserUpdate(experienceLevel="god-tier")
    assert "invalid experienceLevel" in str(excinfo.value)

def test_user_update_validation_ambition_level_invalid():
    with pytest.raises(ValidationError) as excinfo:
        UserUpdate(ambitionLevel="lazy")
    assert "invalid ambitionLevel" in str(excinfo.value)

def test_user_update_validation_work_days_invalid():
    with pytest.raises(ValidationError) as excinfo:
        UserUpdate(workDays=["Funday"])
    assert "invalid day: Funday" in str(excinfo.value)

def test_user_update_validation_team_size_negative():
    with pytest.raises(ValidationError) as excinfo:
        UserUpdate(teamSize=-1)
    assert "Input should be greater than or equal to 0" in str(excinfo.value)

def test_user_base_validation_role_invalid():
    with pytest.raises(ValidationError) as excinfo:
        UserBase(email="test@example.com", first_name="Test", role="superhero")
    assert "role must be one of: agent, coach, partner" in str(excinfo.value)

def test_user_update_validation_valid():
    update = UserUpdate(
        firstName="Updated",
        experienceLevel="veteran",
        ambitionLevel="aggressive",
        workDays=["Mon", "Wed", "Fri"],
        teamSize=10
    )
    assert update.firstName == "Updated"
    assert update.experienceLevel == "veteran"

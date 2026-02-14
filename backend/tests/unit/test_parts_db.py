import pytest

from app.parts_db.db import PartsDB


@pytest.fixture
async def db(tmp_path):
    database = PartsDB(str(tmp_path / "test.db"))
    await database.initialize()
    await database.seed()
    return database


@pytest.mark.asyncio
async def test_get_all_parts(db):
    parts = await db.get_all()
    assert len(parts) >= 300


@pytest.mark.asyncio
async def test_search_by_category(db):
    boards = await db.search(category="board")
    assert len(boards) >= 5
    assert all(p.category == "board" for p in boards)


@pytest.mark.asyncio
async def test_search_sensors(db):
    sensors = await db.search(category="sensor")
    assert len(sensors) >= 40


@pytest.mark.asyncio
async def test_search_by_interface(db):
    i2c_parts = await db.search(interface="i2c")
    assert len(i2c_parts) >= 5


@pytest.mark.asyncio
async def test_get_by_mpn(db):
    part = await db.get_by_mpn("ESP32-DEVKITC-V4")
    assert part is not None
    assert "ESP32" in part.name


@pytest.mark.asyncio
async def test_search_by_subcategory(db):
    temp_sensors = await db.search(category="sensor", sensor_type="temperature")
    assert len(temp_sensors) >= 3


@pytest.mark.asyncio
async def test_platform_filter(db):
    pico_parts = await db.search(platform="pico")
    assert all("pico" in p.platform_compatibility for p in pico_parts)


@pytest.mark.asyncio
async def test_get_summary(db):
    summary = await db.get_summary()
    assert "ESP32" in summary
    assert len(summary.split("\n")) >= 300


@pytest.mark.asyncio
async def test_displays_exist(db):
    displays = await db.search(category="display")
    assert len(displays) >= 7


@pytest.mark.asyncio
async def test_power_parts_exist(db):
    power = await db.search(category="power")
    assert len(power) >= 10

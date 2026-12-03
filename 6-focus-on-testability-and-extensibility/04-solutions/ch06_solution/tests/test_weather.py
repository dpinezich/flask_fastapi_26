"""Mock the outgoing wttr.in call with respx.

Plain sync test functions are enough: the TestClient drives the async app
internally, and respx intercepts httpx calls at the transport level, so
pytest-asyncio isn't needed for this.
"""
import httpx
import respx


@respx.mock
def test_weather_mocked(client):
    respx.get("https://wttr.in/zurich").mock(
        return_value=httpx.Response(200, text="+5°C")
    )
    r = client.get("/weather?city=zurich")
    assert r.status_code == 200
    assert r.json() == {"city": "zurich", "temp": "+5°C"}


@respx.mock
def test_weather_other_city(client):
    route = respx.get("https://wttr.in/paris").mock(
        return_value=httpx.Response(200, text="+18°C")
    )
    r = client.get("/weather?city=paris")
    assert r.status_code == 200
    assert route.called
    assert r.json()["temp"] == "+18°C"

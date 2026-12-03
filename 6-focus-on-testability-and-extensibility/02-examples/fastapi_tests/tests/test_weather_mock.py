"""Mock outgoing HTTP calls with respx: no real network traffic.

Plain sync test functions are enough: the TestClient drives the async app
internally, and respx intercepts httpx calls at the transport level, so
pytest-asyncio isn't needed for this.
"""
import httpx
import respx


@respx.mock
def test_weather_returns_mocked_temperature(client):
    respx.get("https://wttr.in/zurich").mock(
        return_value=httpx.Response(200, text="+12°C")
    )
    r = client.get("/weather?city=zurich")
    assert r.status_code == 200
    assert r.json() == {"city": "zurich", "temp": "+12°C"}


@respx.mock
def test_weather_uses_provided_city(client):
    route = respx.get("https://wttr.in/berlin").mock(
        return_value=httpx.Response(200, text="+7°C")
    )
    client.get("/weather?city=berlin")
    assert route.called
    assert route.call_count == 1
